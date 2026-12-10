"""FastAPI application: REST API + SSE for the Agentic PDLC platform."""
from __future__ import annotations
import asyncio
import io
import json
import zipfile
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel, Field

from . import db
from .agents.specs import AGENTS, GATES, PACK_AGENTS, PACK_STAGES, STAGES
from .config import settings
from .orchestrator import SKIPPABLE, Engine
from .pack import build as pack_build
from .schemas import (AgentRunOut, ApprovalDecide, ApprovalDecision, ApprovalOut, ArtifactEdit, ArtifactOut,
                      EventOut, RunCreate, RunOut)

engine: Engine | None = None


def get_engine() -> Engine:
    global engine
    if engine is None:
        engine = Engine()
        engine.recover()
    return engine


@asynccontextmanager
async def lifespan(_app: FastAPI):
    get_engine()
    yield


def require_key(x_api_key: str | None = Header(default=None), api_key: str | None = Query(default=None)) -> None:
    if settings.api_key and (x_api_key or api_key) != settings.api_key:
        raise HTTPException(401, "invalid or missing API key")


app = FastAPI(title="Agentic PDLC Platform", version="1.0.0", lifespan=lifespan, dependencies=[Depends(require_key)])
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"])


def _run_or_404(rid: str) -> dict:
    r = db.get_run(rid)
    if not r:
        raise HTTPException(404, "run not found")
    return r


# ------------------------------------------------------------------ meta
@app.get("/api/health")
def health():
    return {"status": "ok", "mode": settings.llm_mode, "model": settings.model if settings.llm_mode == "llm" else None}


@app.get("/api/agents")
def agents():
    return {
        "mode": settings.llm_mode,
        "agents": [{"id": a.id, "name": a.name, "role": a.role, "stages": list(a.stages), "depends_on": list(a.depends_on), "tools": list(a.tools),
                    "responsibilities": list(a.responsibilities),
                    "outputs": [{"key": o.key, "title": o.title, "format": o.format} for o in a.outputs], "skippable": a.id in SKIPPABLE or a.id == "codebase_analyst"} for a in PACK_AGENTS.values()],
        "stages": [{"name": n, "agents": a} for n, a in PACK_STAGES],
        "gates": [{"id": k, "title": v["title"], "policy": v["policy"], "mandatory": k == "production_deploy"} for k, v in GATES.items()],
    }


# ------------------------------------------------------------------ runs
@app.post("/api/runs", response_model=RunOut, status_code=201)
def create_run(body: RunCreate):
    bad = [s for s in body.skip_agents if s not in SKIPPABLE]
    if bad:
        raise HTTPException(422, f"agents cannot be skipped: {bad}. Skippable: {sorted(SKIPPABLE)}")
    eng = get_engine()
    rid = eng.create_run(body.title, body.idea, body.approvals.model_dump(), body.skip_agents, body.target_url)
    eng.start(rid)
    return _run_or_404(rid)


@app.get("/api/runs", response_model=list[RunOut])
def list_runs():
    return db.list_runs()


@app.get("/api/runs/{rid}", response_model=RunOut)
def get_run(rid: str):
    return _run_or_404(rid)


@app.post("/api/runs/{rid}/cancel", response_model=RunOut)
def cancel(rid: str):
    r = _run_or_404(rid)
    if r["status"] in ("completed", "cancelled"):
        raise HTTPException(409, f"run already {r['status']}")
    get_engine().cancel(rid)
    return _run_or_404(rid)


@app.post("/api/runs/{rid}/retry", response_model=RunOut)
def retry(rid: str):
    r = _run_or_404(rid)
    if r["status"] != "failed":
        raise HTTPException(409, "only failed runs can be retried")
    try:
        get_engine().retry(rid)
    except RuntimeError as e:
        raise HTTPException(409, str(e))
    return _run_or_404(rid)


# ------------------------------------------------------------------ events (history + real-time)
@app.get("/api/runs/{rid}/events", response_model=list[EventOut])
def events(rid: str, after: int = 0):
    _run_or_404(rid)
    return db.list_events(rid, after)


@app.get("/api/runs/{rid}/stream")
async def stream(rid: str, request: Request, after: int = 0):
    """Server-Sent Events: pushes new events and run/agent status snapshots in real time."""
    _run_or_404(rid)

    async def gen():
        last, last_snapshot = after, ""
        while True:
            if await request.is_disconnected():
                break
            for e in db.list_events(rid, last):
                last = e["id"]
                yield f"event: log\nid: {e['id']}\ndata: {json.dumps(e)}\n\n"
            r = db.get_run(rid)
            snap = json.dumps({"status": r["status"], "agents": [(a["agent"], a["status"], a["attempts"]) for a in r["agents"]]})
            if snap != last_snapshot:
                last_snapshot = snap
                yield f"event: status\ndata: {json.dumps(RunOut(**r).model_dump(mode='json'))}\n\n"
            else:
                yield ": keep-alive\n\n"
            await asyncio.sleep(0.7)
    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ------------------------------------------------------------------ artifacts
@app.get("/api/runs/{rid}/artifacts", response_model=list[ArtifactOut])
def artifacts(rid: str):
    _run_or_404(rid)
    return db.latest_artifacts(rid)


@app.get("/api/artifacts/{aid}", response_model=ArtifactOut)
def artifact(aid: str):
    a = db.get_artifact(aid)
    if not a:
        raise HTTPException(404, "artifact not found")
    return a


@app.get("/api/runs/{rid}/artifacts/{key}/versions", response_model=list[ArtifactOut])
def versions(rid: str, key: str):
    return db.artifact_versions(rid, key)


@app.put("/api/artifacts/{aid}", response_model=ArtifactOut)
def edit_artifact(aid: str, body: ArtifactEdit, user: str = "human"):
    """Human edit → stored as a NEW version (history preserved). Downstream agents read the latest version."""
    a = db.get_artifact(aid)
    if not a:
        raise HTTPException(404, "artifact not found")
    if a["format"] in ("json", "files"):
        try:
            json.loads(body.content)
        except ValueError as e:
            raise HTTPException(422, f"content must be valid JSON: {e}")
    new = db.add_artifact(a["run_id"], a["agent"], a["key"], a["title"], a["format"], body.content, modified_by=user)
    db.add_event(a["run_id"], "artifact_modified", f"{user} edited '{a['title']}' → v{new['version']}" + (f" ({body.note})" if body.note else ""), agent=a["agent"])
    return new


@app.get("/api/runs/{rid}/export")
def export(rid: str):
    r = _run_or_404(rid)
    buf = io.BytesIO()
    ext = {"markdown": "md", "json": "json", "mermaid": "mmd", "code": "sql", "yaml": "yaml", "html": "html", "files": "json"}
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for a in db.latest_artifacts(rid):
            if a["format"] == "files":
                try:
                    for p, c in json.loads(a["content"]).items():
                        if ".." not in p and not p.startswith(("/", "\\")):
                            z.writestr(f"{a['agent']}/{a['key']}/{p}", c)
                    continue
                except ValueError:
                    pass
            z.writestr(f"{a['agent']}/{a['key']}.{ext.get(a['format'], 'txt')}", a["content"])
        z.writestr("events.json", json.dumps(db.list_events(rid), indent=2))
    name = "".join(ch if ch.isalnum() else "_" for ch in r["title"])[:40]
    return Response(buf.getvalue(), media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="{name}_pdlc.zip"'})


# ------------------------------------------------------------------ approvals (human-in-the-loop)
@app.get("/api/approvals", response_model=list[ApprovalOut])
def approvals(status: str | None = None, run_id: str | None = None):
    return db.list_approvals(run_id, status)


@app.post("/api/approvals/{aid}/decision", response_model=ApprovalOut)
def decide(aid: str, body: ApprovalDecide):
    ap = db.get_approval(aid)
    if not ap:
        raise HTTPException(404, "approval not found")
    if ap["status"] != "pending":
        raise HTTPException(409, f"approval already {ap['status']}")
    if body.decision == ApprovalDecision.reject and not (body.comment and len(body.comment.strip()) >= 3):
        raise HTTPException(422, "a comment is required when rejecting so the agents know what to fix")
    if body.decision == ApprovalDecision.modify and not body.edits:
        raise HTTPException(422, "'modify' requires at least one artifact edit")
    for art_id, content in body.edits.items():
        art = db.get_artifact(art_id)
        if not art or art["run_id"] != ap["run_id"]:
            raise HTTPException(422, f"artifact {art_id} does not belong to this run")
        if art["format"] in ("json", "files"):
            try:
                json.loads(content)
            except ValueError as e:
                raise HTTPException(422, f"edited artifact {art['key']} is not valid JSON: {e}")
    try:
        get_engine().resume(ap["run_id"], {"decision": body.decision.value, "comment": body.comment, "decided_by": body.decided_by, "edits": body.edits})
    except RuntimeError as e:
        raise HTTPException(409, str(e))
    return db.get_approval(aid)


# ------------------------------------------------------------------ production monitoring feed
class Telemetry(BaseModel):
    logs: str = Field(min_length=1, max_length=2_000_000, description="Plain-text or JSON-lines application logs")


@app.post("/api/runs/{rid}/telemetry", status_code=202)
def telemetry(rid: str, body: Telemetry):
    """Feed real production logs; the Monitoring Agent analyses them and appends new artifact versions + backlog items."""
    r = _run_or_404(rid)
    if r["status"] not in ("completed", "awaiting_approval", "failed"):
        raise HTTPException(409, "run is still executing")
    get_engine().run_standalone_agent(rid, "monitoring", {"telemetry": body.logs})
    return {"accepted": True}


# ------------------------------------------------------------------ IDE agent pack (the primary product)
@app.get("/api/pack")
def pack_info():
    """What can be downloaded: IDE targets, file lists and the 15 agents."""
    return {
        "version": pack_build.VERSION,
        "ides": [{"id": k, "description": v, "download": f"/api/pack/{k}.zip", "files": sorted(pack_build.build_files(k))} for k, v in pack_build.IDES.items()],
        "installer": "/api/pack/install.py",
        "agents": [{"id": a.id, "name": a.name, "role": a.role, "stages": list(a.stages), "depends_on": list(a.depends_on)} for a in PACK_AGENTS.values()],
    }


@app.get("/api/pack/install.py")
def pack_installer():
    return Response((pack_build.HERE / "install.py").read_text(encoding="utf-8"), media_type="text/x-python",
                    headers={"Content-Disposition": 'attachment; filename="install.py"'})


@app.get("/api/pack/{ide}.zip")
def pack_zip(ide: str):
    if ide not in pack_build.IDES:
        raise HTTPException(404, f"unknown ide; choose from {list(pack_build.IDES)}")
    return Response(pack_build.build_zip(ide), media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="agentic-pdlc-{ide}.zip"'})
