"""Central orchestration engine built on LangGraph.

Graph (matches the reference workflow; ‖ = parallel branches, ◆ = human approval gate):

  product_manager → business_analyst → ◆requirements
      → ( solution_architect → technical_architect ‖ ui_ux ) → ◆design
      → development → code_review ⟲(rework ≤2) → ( qa ‖ security ‖ accessibility ) → ◆quality
      → devops → ◆production_deploy (cannot be disabled) → deploy → monitoring

Human approvals use LangGraph `interrupt()` + a SQLite checkpointer, so paused runs survive restarts and
resume exactly where they stopped. All agent output/state lives in the DB (source of truth for the UI).
"""
from __future__ import annotations
import json
import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Annotated, Any, TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from . import db
from .agents import runner
from .agents.specs import AGENTS, GATES
from .config import settings

SKIPPABLE = {"ui_ux", "security", "accessibility", "monitoring", "qa", "code_review"}
MAX_REVIEW_CYCLES = 2


class Cancelled(Exception):
    pass


def _merge(a: dict, b: dict) -> dict:
    return {**(a or {}), **(b or {})}


class State(TypedDict, total=False):
    run_id: str
    feedback: Annotated[dict, _merge]   # agent_id -> reviewer feedback to address on next execution
    gates: Annotated[dict, _merge]      # gate_id -> approved|rejected
    review_cycles: int


# ------------------------------------------------------------------ planning
def build_plan(skip: list[str]) -> list[dict]:
    skip_set = set(skip) & SKIPPABLE
    plan: list[dict] = []

    def agent(a: str, deps: list[str]) -> None:
        s = AGENTS[a]
        plan.append({"id": a, "type": "agent", "agent": a, "name": s.name, "depends_on": deps, "stages": list(s.stages), "skipped": a in skip_set})

    def gate(g: str, deps: list[str]) -> None:
        plan.append({"id": f"gate_{g}", "type": "gate", "agent": f"gate_{g}", "name": GATES[g]["title"], "depends_on": deps, "stages": [], "skipped": False})

    agent("product_manager", [])
    agent("business_analyst", ["product_manager"])
    gate("requirements", ["business_analyst"])
    agent("solution_architect", ["gate_requirements"])
    agent("technical_architect", ["solution_architect"])
    agent("ui_ux", ["gate_requirements"])
    gate("design", ["technical_architect", "ui_ux"])
    agent("development", ["gate_design"])
    agent("code_review", ["development"])
    agent("qa", ["code_review"])
    agent("security", ["code_review"])
    agent("accessibility", ["code_review"])
    gate("quality", ["qa", "security", "accessibility"])
    agent("devops", ["gate_quality"])
    gate("production_deploy", ["devops"])
    plan.append({"id": "deploy", "type": "deploy", "agent": "deploy", "name": "Deployment (simulated target)", "depends_on": ["gate_production_deploy"], "stages": ["CI/CD and Deployment"], "skipped": False})
    agent("monitoring", ["deploy"])
    return plan


# ------------------------------------------------------------------ nodes
def _check_cancel(rid: str) -> dict:
    run = db.get_run(rid)
    if not run or run["status"] == "cancelled":
        raise Cancelled()
    return run


def agent_node(agent_id: str):
    def node(state: State) -> dict:
        rid = state["run_id"]
        run = _check_cancel(rid)
        step = next(s for s in run["plan"] if s["id"] == agent_id)
        if step["skipped"]:
            db.set_agent(rid, agent_id, status="skipped")
            db.add_event(rid, "agent_skipped", f"{AGENTS[agent_id].name} skipped by configuration", agent=agent_id)
            return {}
        fb = (state.get("feedback") or {}).get(agent_id, "")
        res = runner.execute_agent(rid, agent_id, feedback=fb)
        if not res["ok"]:
            raise runner.AgentFailure(f"{AGENTS[agent_id].name}: {res['error']}")
        out: dict[str, Any] = {"feedback": {agent_id: ""}}
        if agent_id == "code_review":
            out["review_cycles"] = state.get("review_cycles", 0) + 1
        return out
    return node


def _blocking_review(rid: str) -> bool:
    a = runner.latest_map(rid).get("quality_score")
    try:
        return bool(a) and json.loads(a["content"]).get("verdict") == "changes_requested"
    except ValueError:
        return False


def gate_node(gate_id: str):
    g = GATES[gate_id]

    def node(state: State) -> dict:
        rid = state["run_id"]
        run = _check_cancel(rid)
        enabled = gate_id == "production_deploy" or bool(run["approvals"].get(g["policy"], True))
        if gate_id == "quality" and _blocking_review(rid):
            enabled = True  # unresolved blocking review findings can never be auto-approved
        if not enabled:
            db.add_event(rid, "gate_auto_approved", f"{g['title']} auto-approved by policy", level="info")
            return {"gates": {gate_id: "approved"}}

        pending = [a for a in db.list_approvals(rid, "pending") if a["gate"] == gate_id]
        if pending:
            ap = pending[0]
        else:
            arts = runner.latest_map(rid)
            reviewed = [a for a in arts.values() if a["agent"] in g["after"]]
            summary = _gate_summary(gate_id, arts)
            ap = db.add_approval(rid, gate_id, g["title"], summary, [a["id"] for a in reviewed])
            db.add_event(rid, "approval_requested", f"Approval required: {g['title']}", data={"approval_id": ap["id"], "gate": gate_id}, level="warn")
        db.set_run(rid, status="awaiting_approval")

        decision = interrupt({"approval_id": ap["id"], "gate": gate_id})   # ← pauses the graph until a human decides

        run = _check_cancel(rid)
        d, comment, by = decision["decision"], decision.get("comment"), decision.get("decided_by", "human")
        for aid, content in (decision.get("edits") or {}).items():
            art = db.get_artifact(aid)
            if art and art["run_id"] == rid:
                db.add_artifact(rid, art["agent"], art["key"], art["title"], art["format"], content, modified_by=by)
                db.add_event(rid, "artifact_modified", f"{by} modified '{art['title']}' during approval", agent=art["agent"])
        status = {"approve": "approved", "reject": "rejected", "modify": "modified"}[d]
        db.decide_approval(ap["id"], status, comment, by)
        db.set_run(rid, status="running")
        db.add_event(rid, "approval_decided", f"{g['title']}: {status} by {by}" + (f" – “{comment}”" if comment else ""), data={"approval_id": ap["id"], "decision": status})
        if d == "reject":
            fb = comment or "Rejected by reviewer without comment – revisit assumptions and improve quality."
            for a in g["rework"]:
                db.set_agent(rid, a, status="needs_rework")
            return {"gates": {gate_id: "rejected"}, "feedback": {a: fb for a in g["rework"]}}
        return {"gates": {gate_id: "approved"}}
    return node


def _gate_summary(gate_id: str, arts: dict[str, dict]) -> str:
    def j(k):
        try: return json.loads(arts[k]["content"])
        except Exception: return None
    if gate_id == "quality":
        q, t = j("quality_score"), j("test_execution_report")
        v, a = j("vulnerability_report"), j("a11y_defects")
        return (f"Code quality {q['score']}/100 ({q['verdict']}); " if q else "") + (f"tests {t['summary']['passed']}/{t['summary']['total']} passed; " if t else "") + \
               (f"{len(v)} security finding(s); " if v is not None else "") + (f"{len(a)} automated accessibility defect(s) (manual a11y checks outstanding)." if a is not None else "")
    if gate_id == "production_deploy":
        return "Approve promoting the release to production. Review release notes, deployment configuration and the quality gate results. This action is irreversible without a rollback."
    return f"Review the artifacts produced by: {', '.join(AGENTS[a].name for a in GATES[gate_id]['after'])}."


def deploy_node(state: State) -> dict:
    rid = state["run_id"]
    _check_cancel(rid)
    ap = next((a for a in db.list_approvals(rid) if a["gate"] == "production_deploy" and a["status"] in ("approved", "modified")), None)
    rec = {"status": "SIMULATED", "environment": "production", "approved_by": ap and ap["decided_by"], "approved_at": ap and ap["decided_at"],
           "note": "No real deployment target is configured. Implement `deploy_node` to call your CD system (GitHub Actions environment, Argo CD, Azure DevOps…). Approval above is real and enforced."}
    db.add_artifact(rid, "devops", "deployment_record", "Deployment Record", "json", json.dumps(rec, indent=2))
    db.add_event(rid, "deployed", "Deployment executed (SIMULATED – no real target configured)", agent="devops")
    return {}


def route_after_review(state: State) -> list[str]:
    rid = state["run_id"]
    if _blocking_review(rid) and state.get("review_cycles", 0) <= MAX_REVIEW_CYCLES:
        db.add_event(rid, "rework_loop", "Code review requested changes – returning to Development Agent", agent="code_review", level="warn")
        db.set_agent(rid, "development", status="needs_rework")
        return ["development"]
    if _blocking_review(rid):
        db.add_event(rid, "rework_exhausted", "Blocking findings remain after max rework cycles – escalating to human at quality gate", agent="code_review", level="warn")
    return ["qa", "security", "accessibility"]


def make_route_after_gate(gate_id: str, nxt: list[str]):
    def route(state: State) -> list[str]:
        if (state.get("gates") or {}).get(gate_id) == "rejected":
            return GATES[gate_id]["rework"]
        return nxt
    return route


# ------------------------------------------------------------------ graph assembly
def build_graph(checkpointer):
    g = StateGraph(State)
    for a in AGENTS:
        g.add_node(a, agent_node(a))
    for gid in GATES:
        g.add_node(f"gate_{gid}", gate_node(gid))
    g.add_node("deploy", deploy_node)

    g.add_edge(START, "product_manager")
    g.add_edge("product_manager", "business_analyst")
    g.add_edge("business_analyst", "gate_requirements")
    g.add_conditional_edges("gate_requirements", make_route_after_gate("requirements", ["solution_architect", "ui_ux"]),
                            ["product_manager", "solution_architect", "ui_ux"])
    g.add_edge("solution_architect", "technical_architect")
    g.add_edge(["technical_architect", "ui_ux"], "gate_design")                 # join of parallel branches
    g.add_conditional_edges("gate_design", make_route_after_gate("design", ["development"]),
                            ["solution_architect", "ui_ux", "development"])
    g.add_edge("development", "code_review")
    g.add_conditional_edges("code_review", route_after_review, ["development", "qa", "security", "accessibility"])
    g.add_edge(["qa", "security", "accessibility"], "gate_quality")             # join
    g.add_conditional_edges("gate_quality", make_route_after_gate("quality", ["devops"]), ["development", "devops"])
    g.add_edge("devops", "gate_production_deploy")
    g.add_conditional_edges("gate_production_deploy", make_route_after_gate("production_deploy", ["deploy"]), ["devops", "deploy"])
    g.add_edge("deploy", "monitoring")
    g.add_edge("monitoring", END)
    return g.compile(checkpointer=checkpointer)


class Engine:
    def __init__(self) -> None:
        Path(settings.db_path).parent.mkdir(parents=True, exist_ok=True)
        cp_path = str(Path(settings.db_path).with_name(Path(settings.db_path).stem + "_checkpoints.db"))
        self._cp_conn = sqlite3.connect(cp_path, check_same_thread=False)
        self.graph = build_graph(SqliteSaver(self._cp_conn))
        self.pool = ThreadPoolExecutor(max_workers=8, thread_name_prefix="pdlc-run")
        self._active: set[str] = set()
        self._lock = threading.Lock()

    @staticmethod
    def cfg(rid: str) -> dict:
        return {"configurable": {"thread_id": rid}, "recursion_limit": 120}

    # -- public API
    def create_run(self, title: str, idea: str, approvals: dict, skip: list[str], target_url: str | None) -> str:
        approvals = {**approvals, "production_deploy": True}   # never disable
        plan = build_plan(skip)
        rid = db.create_run(title, idea, approvals, plan, {"target_url": target_url}, settings.llm_mode)
        for s in plan:
            if s["type"] == "agent" and s["skipped"]:
                db.set_agent(rid, s["agent"], status="skipped")
        db.add_event(rid, "run_created", f"Run created in {settings.llm_mode} mode with {sum(1 for s in plan if s['type']=='agent' and not s['skipped'])} agents", data={"plan": [s['id'] for s in plan]})
        return rid

    def start(self, rid: str) -> None:
        self._submit(rid, {"run_id": rid, "feedback": {}, "gates": {}, "review_cycles": 0})

    def resume(self, rid: str, decision: dict) -> None:
        self._submit(rid, Command(resume=decision))

    def retry(self, rid: str) -> None:
        db.set_run(rid, status="running", error=None)
        self._submit(rid, None)

    def cancel(self, rid: str) -> None:
        db.set_run(rid, status="cancelled")
        db.add_event(rid, "run_cancelled", "Run cancelled by user", level="warn")

    def recover(self) -> None:
        """On startup: runs that were mid-execution cannot continue silently – mark failed so a human can retry."""
        for r in db.list_runs():
            if r["status"] in ("running", "pending"):
                db.set_run(r["id"], status="failed", error="Interrupted by server restart – use Retry to resume from the last checkpoint")
                db.add_event(r["id"], "run_interrupted", "Interrupted by server restart", level="error")

    # -- internals
    def _submit(self, rid: str, inp: Any) -> None:
        with self._lock:
            if rid in self._active:
                raise RuntimeError("run is already executing")
            self._active.add(rid)
        db.set_run(rid, status="running")
        self.pool.submit(self._exec, rid, inp)

    def _exec(self, rid: str, inp: Any) -> None:
        try:
            self.graph.invoke(inp, self.cfg(rid))
            snap = self.graph.get_state(self.cfg(rid))
            run = db.get_run(rid)
            if run and run["status"] == "cancelled":
                return
            if snap.next:  # paused at an interrupt
                db.set_run(rid, status="awaiting_approval")
            else:
                db.set_run(rid, status="completed")
                db.add_event(rid, "run_completed", "PDLC run completed")
        except Cancelled:
            pass
        except Exception as e:
            db.set_run(rid, status="failed", error=f"{type(e).__name__}: {str(e)[:800]}")
            db.add_event(rid, "run_failed", f"Run failed: {str(e)[:300]}", level="error")
        finally:
            with self._lock:
                self._active.discard(rid)

    def run_standalone_agent(self, rid: str, agent_id: str, extra: dict) -> None:
        """Re-run a single agent out-of-band (e.g. Monitoring on fresh production telemetry)."""
        def job():
            runner.execute_agent(rid, agent_id, extra=extra)
        self.pool.submit(job)
