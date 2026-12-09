"""SQLite persistence: runs, agent runs, artifacts (versioned), approvals, event log."""
from __future__ import annotations
import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import settings

_lock = threading.RLock()
_conn: sqlite3.Connection | None = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs(
  id TEXT PRIMARY KEY, title TEXT, idea TEXT, status TEXT, mode TEXT,
  approvals TEXT, plan TEXT, config TEXT, error TEXT, created_at TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS agent_runs(
  run_id TEXT, agent TEXT, status TEXT, attempts INTEGER DEFAULT 0,
  started_at TEXT, finished_at TEXT, error TEXT, validation TEXT DEFAULT '[]',
  PRIMARY KEY(run_id, agent));
CREATE TABLE IF NOT EXISTS artifacts(
  id TEXT PRIMARY KEY, run_id TEXT, agent TEXT, key TEXT, title TEXT, format TEXT,
  content TEXT, version INTEGER, created_at TEXT, modified_by TEXT);
CREATE INDEX IF NOT EXISTS ix_art_run ON artifacts(run_id, key, version);
CREATE TABLE IF NOT EXISTS approvals(
  id TEXT PRIMARY KEY, run_id TEXT, gate TEXT, title TEXT, status TEXT, summary TEXT,
  artifact_ids TEXT, comment TEXT, decided_by TEXT, created_at TEXT, decided_at TEXT);
CREATE TABLE IF NOT EXISTS events(
  id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT, ts TEXT, level TEXT,
  agent TEXT, kind TEXT, message TEXT, data TEXT);
CREATE INDEX IF NOT EXISTS ix_ev_run ON events(run_id, id);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def uid() -> str:
    return uuid.uuid4().hex[:12]


def conn() -> sqlite3.Connection:
    global _conn
    with _lock:
        if _conn is None:
            Path(settings.db_path).parent.mkdir(parents=True, exist_ok=True)
            _conn = sqlite3.connect(settings.db_path, check_same_thread=False)
            _conn.row_factory = sqlite3.Row
            _conn.execute("PRAGMA journal_mode=WAL")
            _conn.executescript(SCHEMA)
        return _conn


def reset_for_tests(path: str) -> None:
    global _conn
    with _lock:
        if _conn:
            _conn.close()
        _conn = None
        settings.db_path = path


def _q(sql: str, args: tuple = ()) -> list[dict[str, Any]]:
    with _lock:
        return [dict(r) for r in conn().execute(sql, args).fetchall()]


def _x(sql: str, args: tuple = ()) -> None:
    with _lock:
        c = conn()
        c.execute(sql, args)
        c.commit()


# ---- runs ----
def create_run(title: str, idea: str, approvals: dict, plan: list, config: dict, mode: str) -> str:
    rid = uid()
    t = now()
    _x("INSERT INTO runs VALUES(?,?,?,?,?,?,?,?,?,?,?)",
       (rid, title, idea, "pending", mode, json.dumps(approvals), json.dumps(plan), json.dumps(config), None, t, t))
    for step in (s for s in plan if s["type"] == "agent"):
        _x("INSERT INTO agent_runs(run_id,agent,status) VALUES(?,?,?)", (rid, step["agent"], "pending"))
    return rid


def set_run(rid: str, **fields: Any) -> None:
    fields["updated_at"] = now()
    cols = ", ".join(f"{k}=?" for k in fields)
    _x(f"UPDATE runs SET {cols} WHERE id=?", (*fields.values(), rid))


def get_run(rid: str) -> dict | None:
    r = _q("SELECT * FROM runs WHERE id=?", (rid,))
    if not r:
        return None
    r = r[0]
    for k in ("approvals", "plan", "config"):
        r[k] = json.loads(r[k] or "null")
    r["agents"] = [dict(a, validation=json.loads(a["validation"] or "[]"))
                   for a in _q("SELECT * FROM agent_runs WHERE run_id=? ORDER BY rowid", (rid,))]
    return r


def list_runs() -> list[dict]:
    ids = [r["id"] for r in _q("SELECT id FROM runs ORDER BY created_at DESC")]
    return [get_run(i) for i in ids]  # type: ignore[misc]


def set_agent(rid: str, agent: str, **fields: Any) -> None:
    if "validation" in fields:
        fields["validation"] = json.dumps(fields["validation"])
    cols = ", ".join(f"{k}=?" for k in fields)
    _x(f"UPDATE agent_runs SET {cols} WHERE run_id=? AND agent=?", (*fields.values(), rid, agent))


def get_agent(rid: str, agent: str) -> dict:
    return _q("SELECT * FROM agent_runs WHERE run_id=? AND agent=?", (rid, agent))[0]


# ---- artifacts ----
def add_artifact(rid: str, agent: str, key: str, title: str, fmt: str, content: str, modified_by: str | None = None) -> dict:
    prev = _q("SELECT MAX(version) v FROM artifacts WHERE run_id=? AND key=?", (rid, key))[0]["v"] or 0
    aid = uid()
    _x("INSERT INTO artifacts VALUES(?,?,?,?,?,?,?,?,?,?)",
       (aid, rid, agent, key, title, fmt, content, prev + 1, now(), modified_by))
    return get_artifact(aid)  # type: ignore[return-value]


def get_artifact(aid: str) -> dict | None:
    r = _q("SELECT * FROM artifacts WHERE id=?", (aid,))
    return r[0] if r else None


def latest_artifacts(rid: str) -> list[dict]:
    return _q("""SELECT a.* FROM artifacts a JOIN
        (SELECT key, MAX(version) v FROM artifacts WHERE run_id=? GROUP BY key) m
        ON a.key=m.key AND a.version=m.v WHERE a.run_id=? ORDER BY a.created_at, a.rowid""", (rid, rid))


def artifact_versions(rid: str, key: str) -> list[dict]:
    return _q("SELECT * FROM artifacts WHERE run_id=? AND key=? ORDER BY version", (rid, key))


# ---- approvals ----
def add_approval(rid: str, gate: str, title: str, summary: str, artifact_ids: list[str]) -> dict:
    aid = uid()
    _x("INSERT INTO approvals VALUES(?,?,?,?,?,?,?,?,?,?,?)",
       (aid, rid, gate, title, "pending", summary, json.dumps(artifact_ids), None, None, now(), None))
    return get_approval(aid)  # type: ignore[return-value]


def _appr(r: dict) -> dict:
    r["artifact_ids"] = json.loads(r["artifact_ids"] or "[]")
    return r


def get_approval(aid: str) -> dict | None:
    r = _q("SELECT * FROM approvals WHERE id=?", (aid,))
    return _appr(r[0]) if r else None


def list_approvals(rid: str | None = None, status: str | None = None) -> list[dict]:
    sql, args = "SELECT * FROM approvals WHERE 1=1", []
    if rid:
        sql += " AND run_id=?"; args.append(rid)
    if status:
        sql += " AND status=?"; args.append(status)
    return [_appr(r) for r in _q(sql + " ORDER BY created_at DESC", tuple(args))]


def decide_approval(aid: str, status: str, comment: str | None, by: str) -> None:
    _x("UPDATE approvals SET status=?, comment=?, decided_by=?, decided_at=? WHERE id=?",
       (status, comment, by, now(), aid))


# ---- events ----
def add_event(rid: str, kind: str, message: str, agent: str | None = None, level: str = "info", data: dict | None = None) -> None:
    _x("INSERT INTO events(run_id,ts,level,agent,kind,message,data) VALUES(?,?,?,?,?,?,?)",
       (rid, now(), level, agent, kind, message, json.dumps(data or {})))


def list_events(rid: str, after: int = 0) -> list[dict]:
    return [dict(e, data=json.loads(e["data"] or "{}")) for e in
            _q("SELECT * FROM events WHERE run_id=? AND id>? ORDER BY id", (rid, after))]
