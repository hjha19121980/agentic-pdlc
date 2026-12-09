"""Executes a single agent: context -> real tools -> (LLM | simulated) generation -> validation -> persist -> messages."""
from __future__ import annotations
import json
import re
from typing import Any

from .. import db, llm
from ..config import settings
from ..tools import a11y as a11y_tool
from ..tools import log_analysis, sandbox, static_analysis as sa
from . import sample_app
from .offline import GENERATORS, Ctx
from .specs import AGENTS, AgentSpec

MAX_CTX_PER_ARTIFACT = 6000
MAX_CTX_TOTAL = 70000


class AgentFailure(Exception):
    pass


# ------------------------------------------------------------------ dependency / context helpers
def upstream_ids(agent_id: str) -> set[str]:
    out: set[str] = set()
    stack = list(AGENTS[agent_id].depends_on)
    while stack:
        a = stack.pop()
        if a not in out:
            out.add(a)
            stack.extend(AGENTS[a].depends_on)
    return out


def latest_map(run_id: str) -> dict[str, dict]:
    return {a["key"]: a for a in db.latest_artifacts(run_id)}


def _files(arts: dict[str, dict], *keys: str) -> dict[str, str]:
    files: dict[str, str] = {}
    for k in keys:
        if k in arts:
            try:
                d = json.loads(arts[k]["content"])
                if isinstance(d, dict):
                    files.update({p: c for p, c in d.items() if isinstance(c, str)})
            except ValueError:
                pass
    return files


def inbox_for(run_id: str, agent_id: str) -> list[str]:
    return [f"from {e['data'].get('from')}: {e['data'].get('text')}" for e in db.list_events(run_id)
            if e["kind"] == "agent_message" and e["data"].get("to") == agent_id][-10:]


def send_message(run_id: str, frm: str, to: str, text: str) -> None:
    db.add_event(run_id, "agent_message", f"{AGENTS[frm].name} → {AGENTS[to].name}: {text[:140]}", agent=frm,
                 data={"from": frm, "to": to, "text": text[:2000]})


# ------------------------------------------------------------------ real tool phases
def tools_code_review(arts):
    files = _files(arts, "source_code", "unit_tests")
    analysis = sa.analyze_python(files)
    return {"analysis": analysis, "score": sa.quality_score(analysis)}


def tools_security(arts):
    files = _files(arts, "source_code", "unit_tests", "deployment_config", "test_scripts")
    a = sa.analyze_python(files)
    vulns = [f for f in a["findings"] if f.get("category") == "security"] + sa.scan_dependencies(files)
    seen, uniq = set(), []
    for f in vulns:
        k = (f["file"], f["line"], f["rule"])
        if k not in seen:
            seen.add(k); uniq.append(f)
    return {"vulns": uniq}


def tools_accessibility(arts, run):
    html = arts.get("wireframes", {}).get("content", "")
    defects = a11y_tool.static_html_checks(html) if html else []
    try:
        defects += a11y_tool.contrast_checks(json.loads(arts["design_system"]["content"]))
    except Exception:
        pass
    target = (run.get("config") or {}).get("target_url")
    axe = a11y_tool.axe_scan(url=target, html=None if target else html) if (html or target) else {"available": False, "reason": "no HTML or target URL", "violations": []}
    defects += axe["violations"]
    return {"defects": defects, "manual": a11y_tool.MANUAL_CHECKS, "axe": axe}


def validate_devops_config(files: dict[str, str]) -> list[str]:
    out = []
    df = files.get("Dockerfile", "")
    if df:
        if not re.search(r"^USER\s+(?!root)", df, re.M): out.append("Dockerfile: container runs as root (add a non-root USER)")
        if re.search(r"^FROM\s+\S+:latest", df, re.M): out.append("Dockerfile: base image uses ':latest' tag")
        if "HEALTHCHECK" not in df: out.append("Dockerfile: no HEALTHCHECK")
    for p, t in files.items():
        if p.startswith("k8s/") and "kind: Deployment" in t:
            for needle, msg in [("readinessProbe", "no readinessProbe"), ("livenessProbe", "no livenessProbe"), ("resources", "no resource requests/limits"), ("runAsNonRoot", "runAsNonRoot not set")]:
                if needle not in t: out.append(f"{p}: {msg}")
    out += [f"{f['file']}:{f['line']} {f['title']}" for f in sa.scan_secrets(files)]
    try:
        import yaml  # type: ignore
        for p, t in files.items():
            if p.endswith((".yml", ".yaml")):
                try: yaml.safe_load(t)
                except Exception as e: out.append(f"{p}: invalid YAML ({str(e)[:80]})")
    except ImportError:
        pass
    return out


def run_qa_execution(arts: dict[str, dict], qa_scripts: dict[str, str]) -> dict:
    files = {**_files(arts, "source_code", "unit_tests"), **qa_scripts}
    res = sandbox.run_python_tests(files)
    last = res["results"][-1] if res["results"] else {"stderr": "", "stdout": "", "exit": -1}
    compiled_ok = all(r["exit"] == 0 for r in res["results"][:-1])
    summ = sandbox.parse_unittest(last["stderr"])
    if not compiled_ok:
        summ["errors"] += 1
        summ["failing_tests"].append("py_compile failed: " + (res["results"][0]["stderr"][-300:] if res["results"] else ""))
    return {"summary": summ, "sandbox": res["sandbox"], "commands": res["results"], "exit_code": last["exit"]}


# ------------------------------------------------------------------ validation
MERMAID = ("flowchart", "graph", "sequenceDiagram", "journey", "classDiagram", "erDiagram", "stateDiagram", "gantt")
JSON_SHAPES = {"feature_backlog": ("id", "title", "priority"), "user_stories": ("id", "as_a", "i_want", "acceptance_criteria"),
               "test_cases": ("id", "title", "steps"), "rtm": ("requirement_id",), "tech_recommendations": ("area", "choice")}


def validate(spec: AgentSpec, outputs: dict[str, str]) -> list[str]:
    issues = []
    for o in spec.outputs:
        v = outputs.get(o.key)
        if not v or not v.strip():
            issues.append(f"missing artifact '{o.key}'"); continue
        if o.format in ("json", "files"):
            try:
                d = json.loads(v)
            except ValueError as e:
                issues.append(f"'{o.key}' is not valid JSON ({e})"); continue
            if o.format == "files" and (not isinstance(d, dict) or not all(isinstance(x, str) for x in d.values())):
                issues.append(f"'{o.key}' must be an object mapping path -> file content")
            if o.key in JSON_SHAPES:
                if not isinstance(d, list) or not d:
                    issues.append(f"'{o.key}' must be a non-empty JSON array")
                else:
                    miss = [f for f in JSON_SHAPES[o.key] if f not in d[0]]
                    if miss: issues.append(f"'{o.key}' items missing fields {miss}")
        elif o.format == "mermaid" and not v.lstrip().startswith(MERMAID):
            issues.append(f"'{o.key}' is not a recognised Mermaid diagram")
        elif o.format == "html" and "<html" not in v.lower():
            issues.append(f"'{o.key}' is not a complete HTML document")
        elif o.format == "markdown" and len(v.strip()) < 40:
            issues.append(f"'{o.key}' is too short")
    return issues


# ------------------------------------------------------------------ LLM prompt
def build_prompt(spec: AgentSpec, run: dict, arts: dict[str, dict], up: set[str], feedback: str, inbox: list[str], tools_note: str) -> tuple[str, str]:
    ctx, used = [], 0
    for a in arts.values():
        if a["agent"] in up and used < MAX_CTX_TOTAL:
            body = a["content"][:MAX_CTX_PER_ARTIFACT]
            used += len(body)
            ctx.append(f"### [{a['agent']}] {a['key']} (v{a['version']}, {a['format']})\n{body}")
    outs = "\n".join(f"- {o.key} ({o.format}): {o.title}. {o.description}" for o in spec.outputs)
    system = (f"{spec.system_prompt}\nYou are the {spec.name} in an enterprise Agentic PDLC platform. Work only from the provided context; "
              "state assumptions explicitly; never invent credentials; never include real secrets. You collaborate with other agents and may send them short messages.")
    user = f"""# Product: {run['title']}
## Idea
{run['idea']}

## Upstream artifacts (shared context)
{chr(10).join(ctx) or '(none – you are the first agent)'}

## Messages from other agents
{chr(10).join(inbox) or '(none)'}

## Human reviewer feedback to address
{feedback or '(none)'}

## Real tool results you MUST ground your output in
{tools_note or '(no tools for this agent)'}

## Required output
Produce EXACTLY these artifacts, each introduced by a line `=== ARTIFACT: <key> ===` followed by its content (no code fences around the whole artifact):
{outs}
Format rules: json → valid JSON only; files → one JSON object mapping relative path to file content; mermaid → raw Mermaid (no fences); html → one complete document.
Optionally end with messages for other agents, each introduced by `=== MESSAGE to:<agent_id> ===` (valid ids: {', '.join(AGENTS)})."""
    return system, user


# ------------------------------------------------------------------ main entry
def execute_agent(run_id: str, agent_id: str, feedback: str = "", extra: dict | None = None) -> dict[str, Any]:
    spec = AGENTS[agent_id]
    run = db.get_run(run_id)
    assert run
    mode = settings.llm_mode
    attempts_before = db.get_agent(run_id, agent_id)["attempts"]
    db.set_agent(run_id, agent_id, status="running", started_at=db.now(), finished_at=None, error=None)
    db.add_event(run_id, "agent_started", f"{spec.name} started ({mode} mode)" + (" – addressing feedback" if feedback else ""), agent=agent_id)

    last_issues: list[str] = []
    max_attempts = settings.max_retries + 1
    for attempt in range(1, max_attempts + 1):
        db.set_agent(run_id, agent_id, attempts=attempts_before + attempt)
        try:
            fb = feedback + ("\nPrevious attempt failed validation: " + "; ".join(last_issues) if last_issues else "")
            outputs, tool_data, msgs = _produce(run, spec, mode, fb, extra or {})
            issues = validate(spec, outputs) + tool_data.pop("_issues", [])
        except Exception as e:  # LLM/network/tool error → retry
            issues = [f"{type(e).__name__}: {str(e)[:300]}"]
            outputs, tool_data, msgs = {}, {}, []
        if not issues:
            _persist(run_id, spec, outputs, tool_data, msgs)
            db.set_agent(run_id, agent_id, status="completed", finished_at=db.now(), validation=[])
            db.add_event(run_id, "agent_completed", f"{spec.name} completed – {len(outputs)} artifacts", agent=agent_id,
                         data={"artifacts": list(outputs)})
            return {"ok": True}
        last_issues = issues
        db.set_agent(run_id, agent_id, validation=issues)
        db.add_event(run_id, "agent_retry", f"{spec.name} output invalid (attempt {attempt}/{max_attempts}): {'; '.join(issues)[:300]}",
                     agent=agent_id, level="warn")
    db.set_agent(run_id, agent_id, status="failed", finished_at=db.now(), error="; ".join(last_issues)[:1000])
    db.add_event(run_id, "agent_failed", f"{spec.name} FAILED after {max_attempts} attempts: {'; '.join(last_issues)[:300]}", agent=agent_id, level="error")
    return {"ok": False, "error": "; ".join(last_issues)}


def _produce(run: dict, spec: AgentSpec, mode: str, feedback: str, extra: dict) -> tuple[dict[str, str], dict, list[tuple[str, str]]]:
    aid = spec.id
    arts = latest_map(run["id"])
    up = upstream_ids(aid)
    inbox = inbox_for(run["id"], aid)
    tools: dict[str, Any] = {}
    tools_note = ""

    # ---- pre-generation real tools
    if aid == "code_review":
        tools = tools_code_review(arts)
        tools_note = json.dumps({"metrics": tools["analysis"]["metrics"], "findings": tools["analysis"]["findings"][:40], "score": tools["score"]}, indent=1)[:12000]
    elif aid == "security":
        tools = tools_security(arts)
        tools_note = json.dumps(tools["vulns"][:50], indent=1)[:12000]
    elif aid == "accessibility":
        tools = tools_accessibility(arts, run)
        tools_note = json.dumps({"automated_defects": tools["defects"][:60], "axe": {k: v for k, v in tools["axe"].items() if k != "violations"},
                                 "manual_required": [m[1] for m in tools["manual"]]}, indent=1)[:12000]
    elif aid == "devops":
        files = {}
        tools["config_findings"] = []  # filled after generation
        try:
            q = json.loads(arts["quality_score"]["content"]); tools["quality"] = q
        except Exception: pass
        try:
            ex = json.loads(arts["test_execution_report"]["content"]); tools["tests"] = ex["summary"]
        except Exception: pass
        try: tools["sec_count"] = len(json.loads(arts["vulnerability_report"]["content"]))
        except Exception: pass
        try: tools["a11y_count"] = len(json.loads(arts["a11y_defects"]["content"]))
        except Exception: pass
        tools_note = json.dumps({k: v for k, v in tools.items() if k != "config_findings"}, indent=1)
    elif aid == "monitoring":
        text = extra.get("telemetry") or (run.get("config") or {}).get("telemetry")
        src = "supplied logs" if text else "SYNTHETIC SAMPLE (no production telemetry supplied – POST logs to /api/runs/{id}/telemetry for real analysis)"
        tools = {"telemetry": log_analysis.analyze(text or log_analysis.SYNTHETIC_SAMPLE), "source": src}
        tools_note = json.dumps({"source": src, **tools["telemetry"]}, indent=1)[:12000]
    elif aid == "qa" and mode == "simulated":
        tools["execution"] = run_qa_execution(arts, sample_app.QA_SCRIPTS)

    # ---- generation
    msgs: list[tuple[str, str]] = []
    if mode == "llm":
        system, user = build_prompt(spec, run, arts, up, feedback, inbox, tools_note)
        text = llm.complete(system, user)
        outputs, msgs = llm.parse_sections(text)
        outputs = {k: v for k, v in outputs.items() if k in {o.key for o in spec.outputs}}
        if aid == "qa":
            try: scripts = json.loads(outputs.get("test_scripts", "{}"))
            except ValueError: scripts = {}
            tools["execution"] = run_qa_execution(arts, scripts if isinstance(scripts, dict) else {})
            s = tools["execution"]["summary"]
            outputs["test_plan"] = outputs.get("test_plan", "") + f"\n\n## Execution result (real, sandbox)\n{s['passed']} passed / {s['total']} run ({s['failed']} failed, {s['errors']} errors)\n"
        if aid == "devops":
            try: tools["config_findings"] = validate_devops_config(json.loads(outputs.get("deployment_config", "{}")))
            except ValueError: pass
    else:
        ctx = Ctx(run, {k: v["content"] for k, v in arts.items()}, tools, feedback, inbox)
        outputs = GENERATORS[aid](ctx)
        if aid == "devops":
            tools["config_findings"] = validate_devops_config(json.loads(outputs["deployment_config"]))
            outputs["deployment_report"] = GENERATORS[aid](Ctx(run, {k: v["content"] for k, v in arts.items()}, tools, feedback, inbox))["deployment_report"]

    # ---- authoritative, tool-derived artifacts (override model output)
    issues: list[str] = []
    if aid == "development":
        try:
            src, tst = json.loads(outputs["source_code"]), json.loads(outputs["unit_tests"])
            res = sandbox.run_python_tests({**src, **tst})
            last = res["results"][-1]
            s = sandbox.parse_unittest(last["stderr"])
            ok = all(r["exit"] == 0 for r in res["results"])
            outputs["pull_request"] += ("\n\n## Sandbox report (real execution)\n" f"- Isolation: {res['sandbox']}\n- Compile + unit tests: **{'PASS' if ok else 'FAIL'}** – {s['passed']}/{s['total']} tests passed\n"
                                        + ("" if ok else "\n```\n" + (last["stderr"] or last["stdout"])[-1500:] + "\n```\n"))
            tools["sandbox_ok"] = ok
            if not ok:
                issues.append("sandbox: generated code failed to compile or unit tests failed: " + (last["stderr"] or "")[-400:])
        except ValueError:
            pass  # validate() reports the format problem
    if aid == "code_review":
        outputs["quality_score"] = json.dumps(tools["score"], indent=2)
        outputs["code_security_findings"] = json.dumps([f for f in tools["analysis"]["findings"] if f.get("category") == "security"], indent=2)
    if aid == "security":
        outputs["vulnerability_report"] = json.dumps(tools["vulns"], indent=2)
    if aid == "qa":
        outputs["test_execution_report"] = json.dumps(tools["execution"], indent=2)
    if aid == "accessibility":
        outputs["a11y_defects"] = json.dumps(tools["defects"], indent=2)
        outputs["wcag_matrix"] = json.dumps(_wcag_matrix(tools), indent=2)
    tools["_issues"] = issues
    return outputs, tools, msgs


def _wcag_matrix(t: dict) -> list[dict]:
    failed = {}
    for d in t["defects"]:
        for sc in str(d["criterion"]).split(","):
            failed.setdefault(sc.strip(), []).append(d["message"])
    rows = [{"criterion": sc, "name": next((d["name"] for d in t["defects"] if sc in str(d["criterion"])), ""), "status": "fail", "method": "automated", "details": m[:3]} for sc, m in failed.items()]
    covered = [("1.1.1", "Non-text Content"), ("1.3.1", "Info and Relationships"), ("2.4.1", "Bypass Blocks"), ("2.4.2", "Page Titled"), ("3.1.1", "Language of Page"),
               ("3.3.2", "Labels or Instructions"), ("4.1.2", "Name, Role, Value"), ("1.4.3", "Contrast (Minimum) – design tokens"), ("1.4.10", "Reflow (viewport meta only)")]
    rows += [{"criterion": sc, "name": n, "status": "pass-automated-partial", "method": "automated", "details": ["No automated violation; does not prove full conformance"]} for sc, n in covered if sc not in failed]
    rows += [{"criterion": sc, "name": n, "status": "manual-required", "method": "manual", "details": ["Cannot be verified automatically"]} for sc, n, _ in t["manual"]]
    return rows


# ------------------------------------------------------------------ persistence + messages
def _persist(run_id: str, spec: AgentSpec, outputs: dict[str, str], tools: dict, msgs: list[tuple[str, str]]) -> None:
    ids = []
    for o in spec.outputs:
        a = db.add_artifact(run_id, spec.id, o.key, o.title, o.format, outputs[o.key])
        ids.append(a["id"])
    aid = spec.id
    if aid == "qa":  # traceability: link test cases to RTM
        arts = latest_map(run_id)
        try:
            rtm, cases = json.loads(arts["rtm"]["content"]), json.loads(outputs["test_cases"])
            for r in rtm:
                r["test_case_ids"] = [c["id"] for c in cases if c["story_id"] in r["story_ids"]]
                r["status"] = "tested" if r["test_case_ids"] else r["status"]
            db.add_artifact(run_id, "qa", "rtm", "Requirement Traceability Matrix", "json", json.dumps(rtm, indent=2), modified_by="qa")
        except (KeyError, ValueError):
            pass
    # automatic inter-agent messages derived from real findings
    if aid == "code_review":
        s = tools["score"]
        send_message(run_id, aid, "development", f"Review verdict {s['verdict']}, score {s['score']}, {s['blocking_findings']} blocking finding(s).")
    if aid == "security" and tools["vulns"]:
        send_message(run_id, aid, "development", f"{len(tools['vulns'])} security finding(s); see vulnerability_report.")
    if aid == "qa":
        s = tools["execution"]["summary"]
        send_message(run_id, aid, "development", f"{s['passed']}/{s['total']} tests passed; failing: {', '.join(s['failing_tests'][:3]) or 'none'}.")
        send_message(run_id, aid, "devops", "Test execution report available; release notes should cite it.")
    if aid == "accessibility":
        send_message(run_id, aid, "ui_ux", f"{len(tools['defects'])} automated accessibility defect(s); {len(tools['manual'])} manual checks outstanding.")
    if aid == "monitoring":
        send_message(run_id, aid, "product_manager", f"{len(json.loads(outputs['improvement_backlog']))} improvement item(s) proposed from production telemetry.")
    for to, text in msgs:
        if to in AGENTS and to != aid and text:
            send_message(run_id, aid, to, text)
