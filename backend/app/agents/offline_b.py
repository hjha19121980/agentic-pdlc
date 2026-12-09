"""Simulated generators, part B: Development, Code Review, QA, Security, Accessibility, DevOps, Monitoring.
Tool-backed sections (analysis, execution, scans, telemetry) are REAL results passed in via ctx.tools."""
from __future__ import annotations
import json
import re

from . import sample_app
from .offline_common import BANNER, Ctx, md_table, slug


def development(c: Ctx) -> dict[str, str]:
    src, tests = dict(sample_app.SOURCE), dict(sample_app.UNIT_TESTS)
    mig = "-- 0001_init.sql (generated)\nBEGIN;\n" + (c.arts.get("db_schema") or "-- schema from Technical Architect not available") + "\nCOMMIT;\n"
    branch = f"feature/{slug(c.title)[:30]}-initial-implementation"
    pr = f"""{BANNER}# Pull Request

**Branch:** `{branch}` → `main`
**Title:** feat: initial implementation of {c.name}

## Summary
Implements the item lifecycle (F1), role checks (F2) and audit trail (F3) per the approved Technical Specification and OpenAPI contract.

## Changes
{md_table([[p, f"{len(t.splitlines())} lines"] for p, t in {**src, **tests}.items() if p.endswith('.py')], ["File", "Size"])}

## Notes
Greenfield – no existing files modified. Real repository PR creation requires a configured Git provider token (not enabled in this build; this artifact is the PR description + patch set).
{c.fb}{c.inbox_md}"""
    return {"source_code": json.dumps(src, indent=2), "unit_tests": json.dumps(tests, indent=2), "db_migrations": mig, "pull_request": pr}


def code_review(c: Ctx) -> dict[str, str]:
    a, q = c.tools["analysis"], c.tools["score"]
    fnd = a["findings"]
    rows = [[f["severity"], f.get("category", ""), f"{f['file']}:{f['line']}", f["title"], f.get("recommendation", "")] for f in fnd]
    rep = f"""{BANNER}# Code Review Report

**Verdict:** `{q['verdict']}`  **Score:** {q['score']}/100 (grade {q['grade']})

## Metrics (measured via AST analysis)
{md_table([[k, v] for k, v in a['metrics'].items()], ['Metric', 'Value'])}

## Findings ({len(fnd)})
{md_table(rows, ['Severity', 'Category', 'Location', 'Finding', 'Recommendation']) if rows else '_No findings._'}

## Scope note
Static analysis covers Python only (complexity, duplication, dangerous calls, secrets, SQL-injection patterns). Design-level and behavioural review needs the LLM reviewer or a human.
{c.fb}"""
    rec = BANNER + "# Recommended Changes\n\n" + ("\n".join(f"{i+1}. **{f['severity'].upper()}** `{f['file']}:{f['line']}` – {f.get('recommendation') or f['title']}" for i, f in enumerate(fnd)) or "No changes required.") + "\n"
    return {"code_review_report": rep, "recommended_changes": rec}


def qa(c: Ctx) -> dict[str, str]:
    stories = c.j("user_stories", [])
    cases, n = [], 1
    for s in stories:
        for k, ac in enumerate(s["acceptance_criteria"]):
            cases.append({"id": f"TC-{n:03d}", "story_id": s["id"], "title": f"{s['id']} AC{k+1}: {ac[:70]}", "type": "functional" if k == 0 else "negative",
                          "steps": [x.strip() for x in re.split(r",\s*(?=when|then)", ac)], "expected": ac.split("then")[-1].strip(), "priority": s["priority"]})
            n += 1
    for ttl, typ in [("API rejects calls without the required role", "security"), ("p95 latency < 300 ms at 200 RPS", "performance"), ("Keyboard-only completion of create-item flow", "accessibility")]:
        cases.append({"id": f"TC-{n:03d}", "story_id": "NFR", "title": ttl, "type": typ, "steps": ["Prepare environment", "Execute scenario"], "expected": ttl, "priority": "Should"})
        n += 1
    ex = c.tools["execution"]
    plan = f"""{BANNER}# Test Plan

## Scope
All Must/Should stories plus NFR checks (security, performance, accessibility). **{len(cases)} test cases.**

## Strategy
{md_table([["Unit", "Developer-authored (stdlib unittest)", "Automated – EXECUTED in sandbox"], ["Acceptance (service level)", "Generated from acceptance criteria", "Automated – EXECUTED in sandbox"], ["API contract", "FastAPI TestClient", "EXECUTED if fastapi+httpx present, otherwise skipped"], ["Performance", "k6/Locust against staging", "NOT executed here"], ["E2E UI", "Playwright", "NOT executed here"]], ["Level", "Approach", "Status"])}

## Entry / exit criteria
Entry: code review verdict not 'changes_requested'. Exit: 100% Must cases pass; no open critical/high defects.

## Execution result (real)
{ex['summary']['passed']} passed / {ex['summary']['total']} run ({ex['summary']['failed']} failed, {ex['summary']['errors']} errors).
{c.fb}"""
    s = ex["summary"]
    defects = BANNER + "# Defect Report\n\n" + ("\n".join(f"## DEF-{i+1}: {f}\n- Severity: high\n- Source: failing test in sandbox run\n- See execution report (stderr tail) for the traceback.\n" for i, f in enumerate(s["failing_tests"])) or "_No failing tests in the executed suite._\n")
    return {"test_plan": plan, "test_cases": json.dumps(cases, indent=2), "test_scripts": json.dumps(sample_app.QA_SCRIPTS, indent=2), "defect_report": defects}


def security(c: Ctx) -> dict[str, str]:
    v = c.tools["vulns"]
    has = lambda k: any(k in (f.get("owasp") or "") for f in v)
    st = lambda k: "findings" if has(k) else "ok"
    checklist = [
        ("A01 Broken Access Control", "Role checks in service layer (unit-tested). Route auth is a header placeholder → must be replaced by OIDC/JWT.", "partial"),
        ("A02 Cryptographic Failures", "No custom crypto detected; TLS termination to be verified in DevOps stage.", st("A02")),
        ("A03 Injection", "Pydantic validation; scanner checked for string-built SQL / eval / shell.", st("A03")),
        ("A04 Insecure Design", "Threat model not yet performed – STRIDE session recommended.", "manual"),
        ("A05 Security Misconfiguration", "CORS / security headers must be validated on the deployed environment.", "manual"),
        ("A06 Vulnerable Components", "Checked against a small built-in advisory list only; run pip-audit/OSV in CI.", st("A06")),
        ("A07 Identification & Auth Failures", "Header-based identity is a placeholder; secret scan result below.", "findings" if has("A07") else "partial"),
        ("A08 Software & Data Integrity", "Dependency pinning / provenance policy needed in CI.", "manual"),
        ("A09 Logging & Monitoring Failures", "Audit trail implemented; structured logging to be verified.", "partial"),
        ("A10 SSRF", "Webhook URLs must be https and allow-listed (F6 not yet implemented).", "manual"),
    ]
    by = lambda s: sum(1 for f in v if f["severity"] == s)
    sa = f"""{BANNER}# Security Assessment

**Automated findings:** {len(v)} (critical {by('critical')}, high {by('high')}, medium {by('medium')}, low {by('low')})

## OWASP Top 10 (2021) status
{md_table([[a, b, s] for a, b, s in checklist], ['Category', 'Assessment', 'Status'])}

## Scope & limits
Automated: AST pattern scan, secret regexes, dependency advisory list. **Not performed:** DAST, penetration test, threat modelling, infrastructure review – these need human security engineers.
{c.fb}"""
    rem = BANNER + "# Remediation Recommendations\n\n" + ("\n".join(f"{i+1}. **{f['severity'].upper()}** {f['title']} (`{f['file']}:{f['line']}`) – {f.get('recommendation', 'Remediate per OWASP guidance.')}" for i, f in enumerate(v)) or "No automated findings.") + """

### Standing recommendations
1. Replace header-based identity with OIDC/JWT validation (issuer, audience, expiry) before any real deployment.
2. Add rate limiting and security headers at the gateway.
3. Add `pip-audit`/OSV and secret scanning (e.g. gitleaks) to CI.
4. Run a STRIDE threat-modelling session.
"""
    return {"security_assessment": sa, "security_remediation": rem}


def accessibility(c: Ctx) -> dict[str, str]:
    t = c.tools
    defects, manual, axe = t["defects"], t["manual"], t["axe"]
    axe_line = f"executed, {len(axe['violations'])} violation(s)" if axe["available"] else "NOT executed – " + axe["reason"]
    a = f"""{BANNER}# Accessibility Assessment (WCAG 2.2 AA)

## What was checked
- **Automated – built-in static HTML checks** on the wireframe and **design-token contrast**: {len(defects)} issue(s).
- **Automated – axe-core via Playwright:** {axe_line}

## ⚠ Requires manual testing ({len(manual)} items)
Automated tools detect only a fraction of WCAG issues. These criteria **cannot** be confirmed automatically and are *not* claimed as passing:

{md_table([[m[0], m[1], m[2]] for m in manual], ['SC', 'Criterion', 'Level'])}

## Result
{'No automated defects found. **This is not a conformance claim** – the manual checks above remain open.' if not defects else f'{len(defects)} automated defect(s) found – see the defects list.'}
{c.fb}"""
    rem = BANNER + "# Accessibility Remediation\n\n" + ("\n".join(f"{i+1}. **{d['severity']}** WCAG {d['criterion']} {d['name']}: {d['message']}" + (f" → {d['remediation']}" if d.get('remediation') else "") for i, d in enumerate(defects)) or "No automated defects to remediate.") + "\n\n## Manual test plan\nKeyboard walkthrough; NVDA+Firefox and VoiceOver+Safari walkthrough of the create-item flow; 200% zoom / 320px reflow; forced-colors mode.\n"
    return {"a11y_assessment": a, "a11y_remediation": rem}


def devops(c: Ctx) -> dict[str, str]:
    app = slug(c.title)[:30].replace("_", "-")
    ci = f"""name: ci-cd
on:
  push:
    branches: [main]
  pull_request:
permissions:
  contents: read
jobs:
  backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {{python-version: '3.12'}}
      - run: pip install -r requirements.txt pip-audit
      - run: python -m unittest discover -s tests -t . -v
      - run: pip-audit -r requirements.txt
  frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: {{node-version: 22}}
      - run: npm ci && npm run build
  secrets-scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: {{fetch-depth: 0}}
      - uses: gitleaks/gitleaks-action@v2
  image:
    needs: [backend, frontend, secrets-scan]
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: docker build -t ghcr.io/ORG/{app}:${{{{ github.sha }}}} .
  deploy-production:
    needs: image
    runs-on: ubuntu-latest
    environment: production   # configure required reviewers = explicit manual approval
    steps:
      - run: echo "kubectl apply -f k8s/ (rolling update)"
"""
    files = {
        "Dockerfile": "FROM python:3.12-slim\nENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1\nWORKDIR /srv\nCOPY requirements.txt .\nRUN pip install --no-cache-dir -r requirements.txt\nCOPY app ./app\nRUN useradd -r -u 10001 appuser\nUSER 10001\nEXPOSE 8000\nHEALTHCHECK CMD python -c \"import urllib.request;urllib.request.urlopen('http://localhost:8000/health')\"\nCMD [\"uvicorn\",\"app.main:app\",\"--host\",\"0.0.0.0\",\"--port\",\"8000\"]\n",
        "docker-compose.yml": "services:\n  api:\n    build: .\n    ports: ['8000:8000']\n    environment:\n      DATABASE_URL: ${DATABASE_URL}\n    read_only: true\n  db:\n    image: postgres:16\n    environment:\n      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}\n",
        "k8s/deployment.yaml": f"apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: {app}-api\nspec:\n  replicas: 2\n  strategy:\n    type: RollingUpdate\n    rollingUpdate: {{maxUnavailable: 0, maxSurge: 1}}\n  selector:\n    matchLabels: {{app: {app}-api}}\n  template:\n    metadata:\n      labels: {{app: {app}-api}}\n    spec:\n      securityContext: {{runAsNonRoot: true}}\n      containers:\n        - name: api\n          image: ghcr.io/ORG/{app}:TAG\n          ports: [{{containerPort: 8000}}]\n          readinessProbe: {{httpGet: {{path: /health, port: 8000}}}}\n          livenessProbe: {{httpGet: {{path: /health, port: 8000}}, initialDelaySeconds: 10}}\n          resources:\n            requests: {{cpu: 100m, memory: 128Mi}}\n            limits: {{cpu: 500m, memory: 256Mi}}\n          envFrom:\n            - secretRef: {{name: {app}-secrets}}\n",
    }
    val = c.tools["config_findings"]
    q, tt = c.tools.get("quality", {}), c.tools.get("tests", {})
    rn = f"""{BANNER}# Release Notes – {c.name} v0.1.0

## Highlights
- Item lifecycle with enforced state machine (F1)
- Role-based permissions (F2) and audit trail (F3)

## Quality gates (measured in this run)
- Code review score: {q.get('score', 'n/a')}/100
- Tests: {tt.get('passed', 'n/a')} passed of {tt.get('total', 'n/a')} executed
- Open automated security findings: {c.tools.get('sec_count', 'n/a')}
- Automated accessibility defects: {c.tools.get('a11y_count', 'n/a')} (manual a11y checks still outstanding)

## Known limitations
Identity is a header placeholder; in-memory repository (PostgreSQL adapter pending).
{c.fb}"""
    rep = f"""{BANNER}# Deployment Report (plan)

## Recommended strategy
**Rolling update** (maxUnavailable 0) with automatic rollback on failed readiness probes; graduate to **canary** (5% → 25% → 100%) once traffic justifies it.

## Infrastructure configuration validation (built-in checks)
{chr(10).join('- ' + x for x in val) if val else '- No issues found by built-in config checks.'}

## Status
Deployment is **gated**: nothing is deployed until the Production Deployment Approval is granted by a human.
{c.fb}"""
    return {"cicd_config": ci, "deployment_config": json.dumps(files, indent=2), "release_notes": rn, "deployment_report": rep}


def monitoring(c: Ctx) -> dict[str, str]:
    r, src = c.tools["telemetry"], c.tools["source"]
    an = r["anomalies"]
    L = r["latency_ms"]
    rep = f"""{BANNER}# Monitoring Report

**Telemetry source:** {src}

{md_table([["Log lines", r['lines']], ["Requests", r['requests']], ["5xx errors", r['errors_5xx']], ["Error rate", f"{r['error_rate']:.1%}"], ["Latency p50 / p95 / max (ms)", f"{L['p50']} / {L['p95']} / {L['max']}"], ["Levels", r['levels']], ["Status codes", r['status_codes']]], ['Metric', 'Value'])}

## Anomalies
{chr(10).join(f"- **{a['severity'].upper()}** {a['type']}: {a['detail']}" for a in an) or '_None detected._'}
"""
    inc = BANNER + "# Incident Summary\n\n" + ("\n".join(f"## INC-{i+1}: {a['type']}\n- Severity: {a['severity']}\n- Detail: {a['detail']}\n- Suggested first response: check recent deploys, resource saturation, dependency health.\n" for i, a in enumerate(an)) or "No incidents.\n")
    titles = {"error_rate": "Reduce 5xx error rate", "latency": "Improve p95 latency", "repeated_exception": "Fix recurring exception"}
    items = [{"id": f"IMP-{i+1}", "title": titles.get(a["type"], a["type"]), "type": "performance" if a["type"] == "latency" else "bug",
              "priority": "High" if a["severity"] == "high" else "Medium", "evidence": a["detail"]} for i, a in enumerate(an)]
    if not items:
        items.append({"id": "IMP-1", "title": "Add SLO dashboards and alerting", "type": "ops", "priority": "Medium", "evidence": "No anomalies; baseline observability"})
    recs = BANNER + "# Improvement Recommendations\n\n" + "\n".join(f"{i+1}. **{it['title']}** ({it['priority']}) – {it['evidence']}" for i, it in enumerate(items)) + "\n\nThese items are in the Improvement Backlog and can seed the next Product Manager iteration.\n"
    return {"monitoring_report": rep, "incident_summary": inc, "improvement_recommendations": recs, "improvement_backlog": json.dumps(items, indent=2)}
