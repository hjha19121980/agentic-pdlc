#!/usr/bin/env python3
"""pdlc_tools.py – real, dependency-free analysis tools for the Agentic PDLC agents (Python 3.9+, stdlib only).

  python .pdlc/tools/pdlc_tools.py review  <dir> [--out file.json]   AST code analysis + quality score (Python files)
  python .pdlc/tools/pdlc_tools.py secrets <dir>                      secret scan (values are never printed; .env files are not read)
  python .pdlc/tools/pdlc_tools.py deps    <dir>                      requirements.txt vs small built-in advisory list
  python .pdlc/tools/pdlc_tools.py a11y    <file|dir> [--tokens f.json] [--axe URL]   WCAG static checks (+ axe-core via Playwright)
  python .pdlc/tools/pdlc_tools.py logs    <file>                     log analysis: levels, 5xx rate, latency, anomalies
  python .pdlc/tools/pdlc_tools.py extract <file> [--out f.md]       read Word (.docx), Excel (.xlsx), PowerPoint (.pptx), CSV/text into Markdown
  python .pdlc/tools/pdlc_tools.py pii     <dir> [--out f.json]       personal-data pattern scan (values redacted; screening aid, not legal advice)
  python .pdlc/tools/pdlc_tools.py load    <url> [--users N --duration S --p95-ms X --max-error-pct Y --allow-remote]   stdlib HTTP load test (localhost/private by default)

All output is JSON on stdout. Exit code 0 even when findings exist (the agent interprets them).
"""
from __future__ import annotations
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:  # running from the installed pack
    import a11y as a11y_tool
    import docextract
    import log_analysis
    import perf
    import privacy
    import static_analysis as sa
except ImportError:  # running from the platform source tree
    from app.tools import a11y as a11y_tool, docextract, log_analysis, perf, privacy, static_analysis as sa  # type: ignore

for _s in (sys.stdout, sys.stderr):  # Windows consoles default to cp1252
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

IGNORE_DIRS = {".git", "node_modules", ".venv", "venv", "env", "dist", "build", "__pycache__", ".pdlc", "pdlc-docs", ".angular", ".idea", ".vscode", "target", "bin", "obj", ".next", "coverage"}
MAX_BYTES = 500_000
TEXT_EXT = {".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".kt", ".cs", ".go", ".rb", ".php", ".rs", ".json", ".yml", ".yaml", ".toml", ".ini", ".cfg", ".properties", ".xml", ".html", ".sh", ".ps1", ".tf", ".sql", ".md", ".txt", ".env.example", ""}


def _is_secret_file(name: str) -> bool:
    return name == ".env" or (name.startswith(".env.") and not name.endswith((".example", ".sample", ".template")))


def read_files(root: str, exts: set[str] | None = None) -> tuple[dict[str, str], list[str]]:
    files, skipped = {}, []
    if os.path.isfile(root):
        root, only = os.path.dirname(root) or ".", {os.path.basename(root)}
    else:
        only = None
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in IGNORE_DIRS]
        for f in fn:
            if only and f not in only:
                continue
            path = os.path.join(dp, f)
            rel = os.path.relpath(path, root).replace("\\", "/")
            if _is_secret_file(f):
                skipped.append(rel + " (secret file – not read)")
                continue
            ext = os.path.splitext(f)[1].lower()
            if (exts is not None and ext not in exts) or (exts is None and ext not in TEXT_EXT):
                continue
            try:
                if os.path.getsize(path) > MAX_BYTES:
                    skipped.append(rel + " (too large)")
                    continue
                with open(path, encoding="utf-8", errors="strict") as fh:
                    files[rel] = fh.read()
            except (UnicodeDecodeError, OSError):
                skipped.append(rel + " (unreadable/binary)")
    return files, skipped


def emit(obj: object, out: str | None = None) -> None:
    text = json.dumps(obj, indent=2, ensure_ascii=False)
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(text)
    print(text)


def cmd_review(a):
    files, skipped = read_files(a.path, {".py"})
    res = sa.analyze_python(files)
    emit({"scope": f"{len(files)} Python file(s); other languages are NOT analysed by this tool – use the project's own linters", "skipped": skipped,
          "score": sa.quality_score(res), "findings": res["findings"]}, a.out)


def cmd_secrets(a):
    files, skipped = read_files(a.path)
    emit({"scanned_files": len(files), "skipped": skipped, "findings": sa.scan_secrets(files),
          "note": "Pattern-based; run gitleaks/trufflehog for history scanning. Values are redacted."}, a.out)


def cmd_deps(a):
    files, skipped = read_files(a.path, {".txt"})
    emit({"checked": [f for f in files if f.endswith("requirements.txt")], "findings": sa.scan_dependencies(files),
          "note": "Small built-in advisory list ONLY. Also run pip-audit / npm audit / osv-scanner for real coverage."}, a.out)


def cmd_a11y(a):
    out: dict = {"automated_static": [], "axe": None, "manual_required": [{"criterion": c, "name": n, "level": lv} for c, n, lv in a11y_tool.MANUAL_CHECKS],
                 "disclaimer": "Automated checks cover only part of WCAG 2.2 AA. This is NOT a conformance statement; the manual_required list remains open."}
    if a.path:
        files, _ = read_files(a.path, {".html", ".htm", ".cshtml", ".vue", ".svelte"})
        for rel, html in files.items():
            frag = "<html" not in html.lower()
            for d in a11y_tool.static_html_checks(html, fragment=frag):
                out["automated_static"].append({**d, "file": rel})
    if a.tokens:
        try:
            with open(a.tokens, encoding="utf-8") as fh:
                out["automated_static"] += [{**d, "file": a.tokens} for d in a11y_tool.contrast_checks(json.load(fh))]
        except (OSError, ValueError) as e:
            out["tokens_error"] = str(e)
    if a.axe:
        out["axe"] = a11y_tool.axe_scan(url=a.axe)
    emit(out, a.out)


def cmd_logs(a):
    with open(a.path, encoding="utf-8", errors="replace") as fh:
        emit(log_analysis.analyze(fh.read()), a.out)


def cmd_extract(a):
    try:
        res = docextract.extract(a.path, max_chars=a.max_chars)
    except docextract.ExtractError as e:
        emit({"source": os.path.basename(a.path), "error": str(e)})
        sys.exit(1)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(f"<!-- extracted from {res['source']} by pdlc_tools.py extract – verify against the original; images/charts/comments are not included -->\n\n" + res["markdown"] + "\n")
        res = {k: v for k, v in res.items() if k != "markdown"} | {"written_to": a.out}
    emit(res)


def cmd_pii(a):
    files, skipped = read_files(a.path)
    f = privacy.scan_pii(files)
    emit({"scanned_files": len(files), "skipped": skipped, "summary": privacy.summarise(f), "findings": f,
          "note": "Pattern/field-name screening only; values are redacted. Not a legal assessment or a complete DLP scan – a human (DPO / Compliance) decides."}, a.out)


def cmd_load(a):
    res = perf.run_load(a.url, users=a.users, duration=a.duration, method=a.method, allow_remote=a.allow_remote)
    res["checks"] = perf.evaluate(res, a.p95_ms, a.max_error_pct, a.min_rps)
    emit(res, a.out)


def main(argv=None):
    p = argparse.ArgumentParser(prog="pdlc_tools", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn in [("review", cmd_review), ("secrets", cmd_secrets), ("deps", cmd_deps), ("logs", cmd_logs)]:
        s = sub.add_parser(name)
        s.add_argument("path")
        s.add_argument("--out")
        s.set_defaults(fn=fn)
    s = sub.add_parser("extract")
    s.add_argument("path")
    s.add_argument("--out")
    s.add_argument("--max-chars", type=int, default=400000)
    s.set_defaults(fn=cmd_extract)
    s = sub.add_parser("pii")
    s.add_argument("path")
    s.add_argument("--out")
    s.set_defaults(fn=cmd_pii)
    s = sub.add_parser("load")
    s.add_argument("url")
    s.add_argument("--users", type=int, default=10)
    s.add_argument("--duration", type=float, default=10.0)
    s.add_argument("--method", default="GET")
    s.add_argument("--p95-ms", type=float)
    s.add_argument("--max-error-pct", type=float)
    s.add_argument("--min-rps", type=float)
    s.add_argument("--allow-remote", action="store_true")
    s.add_argument("--out")
    s.set_defaults(fn=cmd_load)
    s = sub.add_parser("a11y")
    s.add_argument("path", nargs="?")
    s.add_argument("--tokens")
    s.add_argument("--axe", metavar="URL")
    s.add_argument("--out")
    s.set_defaults(fn=cmd_a11y)
    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
