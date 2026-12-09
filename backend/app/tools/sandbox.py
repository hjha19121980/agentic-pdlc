"""Sandboxed execution of generated code.

Isolation model (honest scope): code runs in a throw-away temp directory, in a subprocess started
with `python -I` (isolated mode), a scrubbed environment (no inherited secrets), a hard wall-clock
timeout and an output cap. This is process-level isolation, NOT a container/VM boundary. For
untrusted production use, replace `run()` with a container runner (e.g. Docker/gVisor, no network).
"""
from __future__ import annotations
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

from ..config import settings

MAX_OUT = 20_000


def _safe_rel(p: str) -> PurePosixPath | None:
    pp = PurePosixPath(p.replace("\\", "/"))
    if pp.is_absolute() or ".." in pp.parts or not pp.parts:
        return None
    return pp


def write_files(root: Path, files: dict[str, str]) -> list[str]:
    skipped = []
    for rel, content in files.items():
        pp = _safe_rel(rel)
        if pp is None or not isinstance(content, str):
            skipped.append(rel)
            continue
        dest = root.joinpath(*pp.parts)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")
    return skipped


def run(files: dict[str, str], commands: list[list[str]], timeout: int | None = None) -> dict:
    timeout = timeout or settings.sandbox_timeout
    results = []
    with tempfile.TemporaryDirectory(prefix="pdlc_sbx_") as td:
        root = Path(td)
        skipped = write_files(root, files)
        env = {"PATH": os.environ.get("PATH", ""), "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
               "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
        for cmd in commands:
            argv = [sys.executable if c == "{python}" else c for c in cmd]
            try:
                p = subprocess.run(argv, cwd=root, env=env, capture_output=True, text=True, timeout=timeout)
                results.append({"cmd": " ".join(cmd[1:] if cmd[0] == "{python}" else cmd), "exit": p.returncode,
                                "stdout": p.stdout[-MAX_OUT:], "stderr": p.stderr[-MAX_OUT:]})
            except subprocess.TimeoutExpired:
                results.append({"cmd": " ".join(cmd), "exit": -1, "stdout": "", "stderr": f"TIMEOUT after {timeout}s"})
    return {"sandbox": "subprocess-isolated (temp dir, scrubbed env, timeout)", "skipped_paths": skipped, "results": results}


def run_python_tests(files: dict[str, str]) -> dict:
    """Compile every .py file, then run stdlib unittest discovery."""
    py = sorted(p for p in files if p.endswith(".py"))
    cmds = [["{python}", "-I", "-m", "py_compile", *py]] if py else []
    cmds.append(["{python}", "-I", "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-v"])
    return run(files, cmds)


def parse_unittest(stderr: str) -> dict:
    import re
    ran = re.search(r"Ran (\d+) tests? in", stderr)
    failed = re.search(r"FAILED \((.*?)\)", stderr)
    n = int(ran.group(1)) if ran else 0
    f = e = 0
    if failed:
        for part in failed.group(1).split(","):
            k, _, v = part.strip().partition("=")
            if k == "failures": f = int(v)
            if k == "errors": e = int(v)
    failures = re.findall(r"^(?:FAIL|ERROR): (.+)$", stderr, re.M)
    return {"total": n, "failed": f, "errors": e, "passed": max(n - f - e, 0), "failing_tests": failures}
