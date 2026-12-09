import json
import time

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.tools import a11y, log_analysis, static_analysis as sa


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def wait(client, rid, statuses, timeout=90):
    t = time.time()
    while time.time() - t < timeout:
        r = client.get(f"/api/runs/{rid}").json()
        if r["status"] in statuses:
            return r
        time.sleep(0.3)
    raise AssertionError(f"timeout waiting for {statuses}; last={r['status']} agents={[(a['agent'], a['status']) for a in r['agents']]}")


def pending(client, rid):
    return client.get("/api/approvals", params={"run_id": rid, "status": "pending"}).json()


def test_full_lifecycle_with_reject_and_modify(client):
    r = client.post("/api/runs", json={"title": "Smart Expense Tracker", "idea": "A web app that lets employees submit and approve expenses."}).json()
    rid = r["id"]
    assert r["approvals"]["production_deploy"] is True
    gates_seen = []

    # gate 1 – reject first, expect PM + BA to re-run with feedback
    wait(client, rid, {"awaiting_approval"})
    ap = pending(client, rid)[0]
    assert ap["gate"] == "requirements"
    assert client.post(f"/api/approvals/{ap['id']}/decision", json={"decision": "reject"}).status_code == 422  # comment required
    client.post(f"/api/approvals/{ap['id']}/decision", json={"decision": "reject", "comment": "Add mobile offline support to scope"})
    time.sleep(1)
    r = wait(client, rid, {"awaiting_approval"})
    ap2 = pending(client, rid)[0]
    assert ap2["gate"] == "requirements" and ap2["id"] != ap["id"]
    vis = next(a for a in client.get(f"/api/runs/{rid}/artifacts").json() if a["key"] == "product_vision")
    assert vis["version"] == 2 and "mobile offline" in vis["content"]

    # approve remaining gates (modify at design gate)
    modified = False
    while True:
        r = wait(client, rid, {"awaiting_approval", "completed", "failed"})
        assert r["status"] != "failed", r["error"]
        if r["status"] == "completed":
            break
        ap = pending(client, rid)[0]
        gates_seen.append(ap["gate"])
        if ap["gate"] == "design" and not modified:
            art = next(a for a in client.get(f"/api/runs/{rid}/artifacts").json() if a["key"] == "adrs")
            res = client.post(f"/api/approvals/{ap['id']}/decision", json={"decision": "modify", "edits": {art["id"]: "# ADRs\nHuman-edited decision log " + "x" * 50}})
            modified = True
        else:
            res = client.post(f"/api/approvals/{ap['id']}/decision", json={"decision": "approve", "decided_by": "tester"})
        assert res.status_code == 200, res.text
        time.sleep(0.8)

    assert gates_seen == ["requirements", "design", "quality", "production_deploy"]
    arts = {a["key"]: a for a in client.get(f"/api/runs/{rid}/artifacts").json()}
    assert len(arts) >= 50
    assert arts["adrs"]["modified_by"] == "tester" or "Human-edited" in arts["adrs"]["content"]
    ex = json.loads(arts["test_execution_report"]["content"])
    assert ex["summary"]["total"] >= 10 and ex["summary"]["failed"] == 0 and ex["summary"]["errors"] == 0
    assert json.loads(arts["quality_score"]["content"])["verdict"] == "approved"
    assert json.loads(arts["deployment_record"]["content"])["status"] == "SIMULATED"
    run = client.get(f"/api/runs/{rid}").json()
    assert all(a["status"] == "completed" for a in run["agents"]), [(a["agent"], a["status"]) for a in run["agents"]]
    ev = client.get(f"/api/runs/{rid}/events").json()
    kinds = {e["kind"] for e in ev}
    assert {"agent_started", "approval_requested", "approval_decided", "agent_message", "deployed", "run_completed"} <= kinds
    assert client.get(f"/api/runs/{rid}/export").headers["content-type"] == "application/zip"
    # monitoring with real telemetry
    assert client.post(f"/api/runs/{rid}/telemetry", json={"logs": log_analysis.SYNTHETIC_SAMPLE}).status_code == 202


def test_production_gate_cannot_be_disabled_and_skips(client):
    r = client.post("/api/runs", json={"title": "Auto Everything", "idea": "Fully automated pipeline test idea.",
                                       "approvals": {"requirements": False, "design": False, "quality": False, "production_deploy": False},
                                       "skip_agents": ["ui_ux", "accessibility"]}).json()
    rid = r["id"]
    r = wait(client, rid, {"awaiting_approval", "failed", "completed"})
    assert r["status"] == "awaiting_approval"
    ap = pending(client, rid)[0]
    assert ap["gate"] == "production_deploy"
    assert {a["agent"]: a["status"] for a in r["agents"]}["ui_ux"] == "skipped"
    client.post(f"/api/runs/{rid}/cancel")
    assert client.post("/api/runs", json={"title": "x y z", "idea": "long enough idea text", "skip_agents": ["product_manager"]}).status_code == 422


def test_tools():
    bad = {"app.py": 'import os\ndef f(x=[]):\n    eval(x)\n    api_key = "abcdefghijklmnop1234"\n    cur.execute(f"select {x}")\n'}
    rules = {f["rule"] for f in sa.analyze_python(bad)["findings"]}
    assert {"mutable-default", "dangerous-call", "secret-detected", "sql-injection"} <= rules
    assert sa.quality_score(sa.analyze_python(bad))["verdict"] == "changes_requested"
    d = a11y.static_html_checks('<html><body><img src="x"><input id="a"><div onclick="x()">hi</div></body></html>')
    assert {"1.1.1", "3.3.2", "4.1.2", "3.1.1"} <= {x["criterion"] for x in d}
    assert a11y.contrast_ratio("#000000", "#ffffff") == 21.0
    assert log_analysis.analyze(log_analysis.SYNTHETIC_SAMPLE)["anomalies"]
