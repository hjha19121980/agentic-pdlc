#!/usr/bin/env python3
"""Install the Agentic PDLC agent pack into a project directory (stdlib only, Python 3.9+).

Interactive (asks which AI assistant you use, then offers connector setup):
  python install.py

Non-interactive:
  python install.py --ide claude-code --target ~/code/my-app
  python install.py --ide all --server http://localhost:8000
  python install.py --ide copilot --zip agentic-pdlc-copilot.zip --setup-mcp skip
  python install.py --ide claude-code --dry-run

Safe by design: never writes outside --target, never overwrites an existing file unless --force
(existing files are reported and skipped), merges into CLAUDE.md / AGENTS.md / copilot-instructions.md between
PDLC markers and adds MCP servers to existing MCP config files without touching your own entries.
Jira / Confluence / GitHub tokens are NEVER written into the project (see .pdlc/tools/pdlc_setup.py).
"""
from __future__ import annotations
import argparse
import io
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

for _s in (sys.stdout, sys.stderr):  # Windows consoles default to cp1252
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

BEGIN = "<!-- PDLC:BEGIN (managed by Agentic PDLC installer) -->"
END = "<!-- PDLC:END -->"
MERGE_FILES = {"CLAUDE.md", "AGENTS.md", ".github/copilot-instructions.md"}
MERGE_JSON = {".mcp.json", ".cursor/mcp.json", ".vscode/mcp.json"}
IDES = ["claude-code", "cursor", "copilot", "generic", "all"]
MENU = [("claude-code", "Claude Code (CLI, VS Code / JetBrains extension, desktop)"), ("cursor", "Cursor"),
        ("copilot", "GitHub Copilot (VS Code / JetBrains / Visual Studio, Agent mode)"), ("generic", "Another assistant (Codex, Windsurf, Kiro, Cline … via AGENTS.md)"),
        ("all", "All of the above")]


EOF_HIT = False  # set when a prompt got no answer because stdin is closed / not a real terminal


def ask(prompt: str, default: str = "") -> str:
    """input() that falls back to the default when there is no usable stdin (CI, closed pipe)."""
    global EOF_HIT
    try:
        return input(prompt).strip() or default
    except EOFError:
        EOF_HIT = True
        print()
        return default


def not_offered_note() -> None:
    print("\nJira, Confluence and GitHub connectors (MCP) – token / PAT setup was NOT offered:\n"
          "  this is not an interactive terminal (for example Git Bash/mintty, a pipe, an IDE task or CI), so the installer cannot ask you.\n"
          "  Set it up now in PowerShell, Command Prompt or your IDE's terminal:\n"
          "      python .pdlc/tools/pdlc_setup.py mcp        (Git Bash: winpty python .pdlc/tools/pdlc_setup.py mcp)\n"
          "  or re-run the installer there. Or pass --setup-mcp now to be prompted during installation.")


def fetch(server: str, ide: str, api_key: str | None) -> bytes:
    req = urllib.request.Request(f"{server.rstrip('/')}/api/pack/{ide}.zip", headers={"X-API-Key": api_key} if api_key else {})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read()
    except (urllib.error.URLError, OSError) as e:
        sys.exit(f"Could not download the pack from {server}: {e}\nTip: download the zip from the PDLC web page and use --zip.")


def merge_block(existing: str, block: str) -> str:
    if BEGIN in existing and END in existing:
        pre, rest = existing.split(BEGIN, 1)
        _, post = rest.split(END, 1)
        return pre + block.strip() + post
    return existing.rstrip() + ("\n\n" if existing.strip() else "") + block.strip() + "\n"


def merge_json(existing: str, new: str) -> str:
    """Add the pack's MCP servers/inputs without touching entries the user already has."""
    try:
        cur = json.loads(existing) if existing.strip() else {}
    except ValueError:
        sys.exit("An existing MCP config file is not valid JSON – fix or remove it, then re-run (nothing was changed for that file).")
    add = json.loads(new)
    for key in ("mcpServers", "servers"):
        if key in add:
            cur.setdefault(key, {})
            for name, cfg in add[key].items():
                cur[key].setdefault(name, cfg)
    if "inputs" in add:
        have = {i.get("id") for i in cur.setdefault("inputs", [])}
        cur["inputs"] += [i for i in add["inputs"] if i.get("id") not in have]
    return json.dumps(cur, indent=2) + "\n"


def choose_ides() -> list[str]:
    print("Which AI coding assistant(s) will run the PDLC agents in this project?")
    for i, (_, label) in enumerate(MENU, 1):
        print(f"  {i}) {label}")
    while True:
        raw = ask("Enter a number, or several separated by commas [1]: ", "1")
        try:
            picks = [MENU[int(x) - 1][0] for x in raw.replace(" ", "").split(",")]
        except (ValueError, IndexError):
            print("  please enter numbers from the list, e.g. 1 or 1,3")
            continue
        return ["all"] if "all" in picks else list(dict.fromkeys(picks))


def install_one(ide: str, target: Path, a: argparse.Namespace) -> dict[str, list[str]]:
    data = Path(a.zip).read_bytes() if a.zip else fetch(a.server, ide, a.api_key)
    res: dict[str, list[str]] = {"created": [], "merged": [], "updated": [], "skipped": []}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            name = info.filename.replace("\\", "/")
            dest = (target / name).resolve()
            if name.startswith("/") or ".." in name.split("/") or target not in dest.parents:
                sys.exit(f"Refusing unsafe path in archive: {name}")
            content = z.read(info)
            if name in MERGE_JSON or name in MERGE_FILES:
                if name in MERGE_JSON and a.no_mcp:
                    continue
                old = dest.read_text(encoding="utf-8") if dest.exists() else ""
                new = merge_json(old, content.decode("utf-8")) if name in MERGE_JSON else merge_block(old, content.decode("utf-8"))
                if not dest.exists() or old != new:
                    res["merged" if dest.exists() else "created"].append(name)
                    if not a.dry_run:
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        dest.write_text(new, encoding="utf-8")
                continue
            if dest.exists():
                if dest.read_bytes() == content:
                    continue
                if not a.force:
                    res["skipped"].append(name)
                    continue
                res["updated"].append(name)
            else:
                res["created"].append(name)
            if not a.dry_run:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(content)
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ide", choices=IDES, help="omit to be asked")
    ap.add_argument("--target", help="project directory (default: ask / current)")
    ap.add_argument("--server", default=os.getenv("PDLC_SERVER", "http://localhost:8000"))
    ap.add_argument("--api-key", default=os.getenv("PDLC_API_KEY"))
    ap.add_argument("--zip", help="install from a local zip instead of downloading")
    ap.add_argument("--force", action="store_true", help="overwrite existing differing files")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-mcp", action="store_true", help="do not install Jira/Confluence/GitHub connector templates")
    ap.add_argument("--setup-mcp", choices=["ask", "now", "skip"], default="ask", help="connector token setup: ask (default, interactive), now, or skip (set up later)")
    a = ap.parse_args()
    interactive = sys.stdin.isatty()

    print("Agentic PDLC installer\n")
    ides = [a.ide] if a.ide else (choose_ides() if interactive else sys.exit("Specify --ide (claude-code|cursor|copilot|generic|all) when not running in a terminal."))
    if a.zip and len(ides) > 1:
        sys.exit("--zip contains one IDE pack; run the installer once per pack.")
    tdir = a.target or (ask("Project directory to install into [current folder]: ") if interactive and not a.ide else "") or "."
    target = Path(tdir).expanduser().resolve()
    if not target.is_dir():
        sys.exit(f"Target directory does not exist: {target}")

    total: dict[str, list[str]] = {"created": [], "merged": [], "updated": [], "skipped": []}
    for ide in ides:
        for k, v in install_one(ide, target, a).items():
            total[k] += v
    tag = "[dry-run] " if a.dry_run else ""
    print(f"\n{tag}Agentic PDLC ({', '.join(ides)}) → {target}")
    print(f"  created {len(total['created'])}, merged {len(total['merged'])}, updated {len(total['updated'])}, skipped (already exists, use --force) {len(total['skipped'])}")
    for n in total["merged"]:
        print(f"  merged  {n}")
    for n in total["skipped"][:10]:
        print(f"  skipped {n}")
    if a.dry_run:
        return

    # ---- connectors (Jira / Confluence / GitHub) – optional, skippable, repeatable
    setup = target / ".pdlc/tools/pdlc_setup.py"
    if a.no_mcp:
        print("\nConnector templates and token setup skipped (--no-mcp). Add them later by re-running the installer without --no-mcp.")
    elif not setup.exists():
        print("\nConnector setup script not found (.pdlc/tools/pdlc_setup.py) – re-run the installer with --force to restore it.")
    if not a.no_mcp and setup.exists():
        choice = a.setup_mcp
        if choice == "ask":
            if interactive:
                print("\nJira, Confluence and GitHub connectors (MCP)\n"
                      "  The agents can read/write Jira, Confluence and GitHub through MCP. You can sign in with the browser or provide a token (PAT).\n"
                      "  Tokens are stored in YOUR user environment – never in the project, never in the chat.")
                print("  1) Set up the connectors now")
                print("  2) Skip for now – set up later with:  python .pdlc/tools/pdlc_setup.py mcp   (default)")
                choice = "now" if ask("Choice [2]: ", "2") == "1" else "skip"
                if EOF_HIT:
                    not_offered_note()
            else:
                choice = "skip"
                not_offered_note()
        if choice == "now":
            subprocess.run([sys.executable, str(setup), "mcp", "--target", str(target)], check=False)
        else:
            print("\nConnector setup skipped. Later: python .pdlc/tools/pdlc_setup.py mcp   (check: python .pdlc/tools/pdlc_setup.py status)")
            print("  (Jira / Confluence / GitHub are not connected yet – the agents work without them.)")

    first = {"claude-code": "/pdlc-start <your product idea>", "cursor": "/pdlc-start in Cursor chat", "copilot": "/pdlc-start in Copilot Chat (Agent mode)",
             "generic": "“Follow .pdlc/workflow.md and start a PDLC run for <idea>”", "all": "your assistant's /pdlc-start command"}[ides[0] if len(ides) == 1 else "all"]
    print(f"\nNext: open {target} in your IDE and run {first}\nDocs: .pdlc/README.md   Tools: python .pdlc/tools/pdlc_tools.py --help")
    if not (target / ".git").exists():
        print("Note: this directory is not a git repository – the Development agent works best on a git branch (git init).")


if __name__ == "__main__":
    main()
