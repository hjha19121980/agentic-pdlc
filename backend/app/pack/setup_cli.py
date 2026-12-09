#!/usr/bin/env python3
"""pdlc_setup.py – set up (or re-set up later) the Jira / Confluence / GitHub MCP connectors. Python 3.9+, stdlib only.

  python .pdlc/tools/pdlc_setup.py mcp       interactive setup – every step can be skipped
  python .pdlc/tools/pdlc_setup.py status    which connectors are configured (never prints secrets)
  python .pdlc/tools/pdlc_setup.py remove    delete the stored tokens / settings from your user environment

Security model
  * Tokens are typed into a hidden prompt, never passed on a command line, never printed, never written into project files.
  * They are stored in YOUR user environment (Windows: HKCU\\Environment, macOS/Linux: ~/.pdlc/env.sh with mode 600).
  * The MCP config files in the project only contain variable NAMES (e.g. ${JIRA_API_TOKEN}), so they are safe to commit.
  * Never paste a token into the AI chat.  Use a least-privilege token and rotate it if it was ever exposed.
"""
from __future__ import annotations
import argparse
import base64
import getpass
import json
import os
import shlex
import sys
import urllib.error
import urllib.request
from pathlib import Path

for _s in (sys.stdout, sys.stderr):  # Windows consoles default to cp1252
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

CONFIG_FILES = {".mcp.json": "claude", ".cursor/mcp.json": "cursor", ".vscode/mcp.json": "vscode"}
ATLASSIAN_VARS = ["JIRA_URL", "JIRA_USERNAME", "JIRA_API_TOKEN", "JIRA_PERSONAL_TOKEN", "CONFLUENCE_URL", "CONFLUENCE_USERNAME", "CONFLUENCE_API_TOKEN", "CONFLUENCE_PERSONAL_TOKEN"]
GITHUB_VAR = "GITHUB_PERSONAL_ACCESS_TOKEN"
OAUTH_URL = "https://mcp.atlassian.com/v1/sse"
GH_URL = "https://api.githubcopilot.com/mcp/"
LINKS = {
    "uv": "https://docs.astral.sh/uv/getting-started/installation/",
    "github_pat": "https://github.com/settings/personal-access-tokens",
    "atlassian_cloud_token": "https://id.atlassian.com/manage-profile/security/api-tokens",
    "atlassian_dc_pat": "https://confluence.atlassian.com/enterprise/using-personal-access-tokens-1026032365.html",
}


# ------------------------------------------------------------------ user-level secret store
def pdlc_home() -> Path:
    return Path(os.environ.get("PDLC_HOME") or Path.home() / ".pdlc")


def _use_registry() -> bool:
    return os.name == "nt" and not os.environ.get("PDLC_HOME")


def _env_sh() -> Path:
    return pdlc_home() / "env.sh"


def _read_env_sh() -> dict[str, str]:
    out: dict[str, str] = {}
    p = _env_sh()
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.startswith("export ") and "=" in line:
                k, v = line[7:].split("=", 1)
                try:
                    out[k] = shlex.split(v)[0] if v else ""
                except ValueError:
                    pass
    return out


def _write_env_sh(d: dict[str, str]) -> None:
    p = _env_sh()
    p.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write("# Agentic PDLC connector settings – contains secrets, keep private (chmod 600)\n")
        for k, v in sorted(d.items()):
            fh.write(f"export {k}={shlex.quote(v)}\n")
    try:
        os.chmod(p, 0o600)
    except OSError:
        pass


def store_set(name: str, value: str) -> None:
    if _use_registry():
        import ctypes
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, value)
        ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, "Environment", 2, 5000, None)   # tell Windows the environment changed
    else:
        d = _read_env_sh()
        d[name] = value
        _write_env_sh(d)


def store_get(name: str) -> str | None:
    if _use_registry():
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                return winreg.QueryValueEx(k, name)[0]
        except OSError:
            return None
    return _read_env_sh().get(name) or os.environ.get(name)


def store_delete(name: str) -> None:
    if _use_registry():
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_SET_VALUE) as k:
                winreg.DeleteValue(k, name)
        except OSError:
            pass
    else:
        d = _read_env_sh()
        if d.pop(name, None) is not None:
            _write_env_sh(d)


def store_where() -> str:
    return "your Windows user environment variables" if _use_registry() else f"{_env_sh()} (mode 600)"


def offer_shell_profile() -> None:
    if _use_registry() or os.environ.get("PDLC_HOME"):
        return
    line = f'[ -f "{_env_sh()}" ] && . "{_env_sh()}"'
    for rc in (Path.home() / ".zshrc", Path.home() / ".bashrc"):
        if rc.exists() and line not in rc.read_text(encoding="utf-8", errors="ignore"):
            if ask_yn(f"Add a line to {rc} so new terminals / IDEs load these settings?", False):
                with open(rc, "a", encoding="utf-8") as fh:
                    fh.write(f"\n# Agentic PDLC connectors\n{line}\n")
                print(f"  added to {rc}")
            else:
                print(f"  To load them yourself add to your shell profile:  {line}")
            return
    print(f"  Load them in your shell with:  . {_env_sh()}   (add it to your shell profile to make it permanent)")


# ------------------------------------------------------------------ prompts
def _in(prompt: str) -> str:
    try:
        return input(prompt).strip()
    except EOFError:
        print()
        return ""


def ask(msg: str, default: str = "") -> str:
    return _in(f"{msg}{f' [{default}]' if default else ''}: ") or default


def ask_yn(msg: str, default: bool = True) -> bool:
    r = _in(f"{msg} [{'Y/n' if default else 'y/N'}]: ").lower()
    return default if not r else r.startswith("y")


def ask_choice(msg: str, options: list[str], default: int) -> int:
    print(msg)
    for i, o in enumerate(options, 1):
        print(f"  {i}) {o}")
    while True:
        r = _in(f"Choice [{default}]: ")
        if not r:
            return default
        if r.isdigit() and 1 <= int(r) <= len(options):
            return int(r)
        print("  please enter one of the numbers above")


def secret(msg: str) -> str:
    label = f"{msg} (input hidden, Enter to skip): "
    return (getpass.getpass(label) if sys.stdin.isatty() else _in(label)).strip()


def https_url(u: str) -> str | None:
    u = u.strip().rstrip("/")
    if u.startswith("https://") or u.startswith("http://localhost"):
        return u
    return None


# ------------------------------------------------------------------ config files
def config_files(target: Path) -> list[tuple[Path, str]]:
    return [(target / rel, kind) for rel, kind in CONFIG_FILES.items() if (target / rel).exists()]


def ref(var: str, kind: str) -> str:
    return f"${{{var}}}" if kind == "claude" else f"${{env:{var}}}"


def update_config(path: Path, kind: str, server: str, entry: dict | None = None, github_env: bool = False) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    key = "servers" if kind == "vscode" else "mcpServers"
    data.setdefault(key, {})
    if entry is not None:
        data[key][server] = entry
    if github_env and "github" in data[key]:
        data[key]["github"].setdefault("headers", {})["Authorization"] = f"Bearer {ref(GITHUB_VAR, kind)}"
        data["inputs"] = [i for i in data.get("inputs", []) if i.get("id") != "github_token"]
        if not data["inputs"]:
            data.pop("inputs", None)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def atlassian_entry(kind: str, cloud: bool, jira: bool, conf: bool) -> dict:
    names = []
    if jira:
        names += ["JIRA_URL"] + (["JIRA_USERNAME", "JIRA_API_TOKEN"] if cloud else ["JIRA_PERSONAL_TOKEN"])
    if conf:
        names += ["CONFLUENCE_URL"] + (["CONFLUENCE_USERNAME", "CONFLUENCE_API_TOKEN"] if cloud else ["CONFLUENCE_PERSONAL_TOKEN"])
    e: dict = {"command": "uvx", "args": ["mcp-atlassian"], "env": {n: ref(n, kind) for n in names}}
    if kind != "cursor":
        e = {"type": "stdio", **e}
    return e


# ------------------------------------------------------------------ verification (optional, status code only)
def http_status(url: str, headers: dict[str, str]) -> str:
    try:
        req = urllib.request.Request(url, headers={**headers, "User-Agent": "pdlc-setup"})
        with urllib.request.urlopen(req, timeout=15) as r:
            return f"OK (HTTP {r.status})"
    except urllib.error.HTTPError as e:
        return f"rejected (HTTP {e.code}) – check the token, its permissions and expiry"
    except (urllib.error.URLError, OSError) as e:
        return f"could not connect ({type(e).__name__})"


# ------------------------------------------------------------------ interactive setup
def setup_atlassian(target: Path) -> str:
    print("\n── Jira & Confluence (Atlassian) ──")
    c = ask_choice("How do you want to connect?", [
        "Sign in with the browser (OAuth) – official Atlassian MCP server, NO token needed (default)",
        "Use an API token / Personal Access Token (PAT) – community server 'mcp-atlassian', needs uv or Docker; also works with Data Center / Server",
        "Skip for now (set up later with: python .pdlc/tools/pdlc_setup.py mcp)"], 1)
    if c == 3:
        return "skipped"
    if c == 1:
        print("  Nothing to store. The first time an agent uses Jira/Confluence your IDE opens a browser login.")
        print("  Claude Code: run /mcp → atlassian → Authenticate.  Cursor: Settings → MCP → log in.  VS Code: open .vscode/mcp.json → Start.")
        return "oauth"
    import shutil
    if not shutil.which("uvx") and not shutil.which("docker"):
        print(f"  ! Neither 'uvx' (uv) nor Docker was found. Install uv first: {LINKS['uv']}  (the settings below can still be saved now)")
    cloud = ask_choice("Which Atlassian product type?", ["Cloud (yourcompany.atlassian.net) – email + API token", "Server / Data Center – Personal Access Token"], 1) == 1
    print(f"  Create the token here: {LINKS['atlassian_cloud_token'] if cloud else LINKS['atlassian_dc_pat']}")
    products = ask_choice("Which products?", ["Jira and Confluence", "Jira only", "Confluence only"], 1)
    jira, conf = products in (1, 2), products in (1, 3)
    values: dict[str, str] = {}
    shared_user = ""
    for prod, on, suffix in (("Jira", jira, ""), ("Confluence", conf, "/wiki")):
        if not on:
            continue
        P = prod.upper()
        hint = f"https://yourcompany.atlassian.net{suffix}" if cloud else f"https://{prod.lower()}.yourcompany.com"
        url = https_url(ask(f"{prod} URL (e.g. {hint})"))
        if not url:
            print(f"  ! {prod}: a valid https:// URL is required – skipping {prod}")
            continue
        values[f"{P}_URL"] = url
        if cloud:
            user = ask(f"{prod} account email", shared_user)
            shared_user = user or shared_user
            values[f"{P}_USERNAME"] = user
        tok = secret(f"{prod} {'API token' if cloud else 'Personal Access Token'}")
        if not tok:
            print(f"  – no token entered, {prod} left unconfigured")
            values = {k: v for k, v in values.items() if not k.startswith(P)}
            continue
        values[f"{P}_API_TOKEN" if cloud else f"{P}_PERSONAL_TOKEN"] = tok
    if not any(k.endswith(("TOKEN",)) for k in values):
        print("  Nothing saved for Atlassian (you can run this again any time).")
        return "skipped"
    if ask_yn("Test the connection now (sends the token only to the URL you entered)?", True):
        for prod in ("Jira", "Confluence"):
            P = prod.upper()
            if f"{P}_URL" not in values:
                continue
            base = values[f"{P}_URL"]
            if cloud:
                auth = "Basic " + base64.b64encode(f"{values[f'{P}_USERNAME']}:{values[f'{P}_API_TOKEN']}".encode()).decode()
                path = "/rest/api/3/myself" if prod == "Jira" else "/rest/api/user/current"
            else:
                auth = "Bearer " + values[f"{P}_PERSONAL_TOKEN"]
                path = "/rest/api/2/myself" if prod == "Jira" else "/rest/api/user/current"
            print(f"  {prod}: {http_status(base + path, {'Authorization': auth, 'Accept': 'application/json'})}")
    for k, v in values.items():
        store_set(k, v)
    for path, kind in config_files(target):
        update_config(path, kind, "atlassian", atlassian_entry(kind, cloud, jira, conf))
        print(f"  updated {path.relative_to(target)} (only variable names, no secrets)")
    print(f"  saved {sum(1 for k in values if 'TOKEN' in k)} token(s) + settings in {store_where()}")
    return "token"


def setup_github(target: Path) -> str:
    print("\n── GitHub ──")
    c = ask_choice("GitHub connection:", ["Enter a Personal Access Token now", "Skip for now (set up later with: python .pdlc/tools/pdlc_setup.py mcp)"], 2)
    if c == 2:
        return "skipped"
    print(f"  Create a fine-grained token (least privilege: only the repositories and permissions you need): {LINKS['github_pat']}")
    tok = secret("GitHub token")
    if not tok:
        print("  no token entered – skipped")
        return "skipped"
    if ask_yn("Test the token now (sends it only to api.github.com)?", True):
        print("  GitHub: " + http_status("https://api.github.com/user", {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}))
    store_set(GITHUB_VAR, tok)
    for path, kind in config_files(target):
        update_config(path, kind, "github", None, github_env=True)
    print(f"  saved in {store_where()}")
    return "token"


def cmd_mcp(a) -> None:
    target = Path(a.target).resolve()
    if not config_files(target):
        print("No MCP config file found (.mcp.json / .cursor/mcp.json / .vscode/mcp.json). Run the PDLC installer first (without --no-mcp).")
    if not sys.stdin.isatty() and not os.environ.get("PDLC_ALLOW_PIPED"):
        sys.exit("This setup is interactive. Run it in a terminal:  python .pdlc/tools/pdlc_setup.py mcp")
    print("Agentic PDLC – connector setup (Jira · Confluence · GitHub)\nEvery step can be skipped and repeated later. Tokens are hidden, never printed and never saved in the project.")
    ra = setup_atlassian(target)
    rg = setup_github(target)
    stored = "token" in (ra, rg)
    if stored:
        offer_shell_profile()
    print("\nSummary: Jira/Confluence = " + {"oauth": "browser sign-in (do it in the IDE)", "token": "token saved", "skipped": "skipped"}[ra] +
          " · GitHub = " + {"token": "token saved", "skipped": "skipped"}[rg])
    if stored:
        print("IMPORTANT: fully restart your IDE (and terminals) so it picks up the new environment variables.")
    if "skipped" in (ra, rg):
        print("Skipped something? Run again later:  python .pdlc/tools/pdlc_setup.py mcp")


def cmd_status(a) -> None:
    target = Path(a.target).resolve()
    files = config_files(target)
    print("MCP config files:", ", ".join(str(p.relative_to(target)) for p, _ in files) or "none")
    mode = "none"
    for p, _ in files:
        servers = json.loads(p.read_text(encoding="utf-8")).get("servers") or json.loads(p.read_text(encoding="utf-8")).get("mcpServers") or {}
        if "atlassian" in servers:
            mode = "token (mcp-atlassian)" if servers["atlassian"].get("command") else "browser OAuth"
            break
    print(f"Jira/Confluence : {mode}")
    for v in ATLASSIAN_VARS:
        if store_get(v):
            print(f"  {v:28s} set")
    print(f"GitHub          : {'token set' if store_get(GITHUB_VAR) else 'no token stored (VS Code will prompt; others need setup)'}")
    print("Secrets are never displayed. Re-run setup:  python .pdlc/tools/pdlc_setup.py mcp")


def cmd_remove(a) -> None:
    names = [n for n in ATLASSIAN_VARS + [GITHUB_VAR] if store_get(n)]
    if not names:
        print("Nothing stored.")
        return
    print("This deletes:", ", ".join(names))
    if ask_yn("Continue?", False):
        for n in names:
            store_delete(n)
        print("Removed. (Revoke the tokens in Atlassian / GitHub too if they should no longer work.)")


def main(argv=None) -> None:
    p = argparse.ArgumentParser(prog="pdlc_setup", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for n, f in (("mcp", cmd_mcp), ("status", cmd_status), ("remove", cmd_remove)):
        s = sub.add_parser(n)
        s.add_argument("--target", default=".", help="project directory (default: current)")
        s.set_defaults(fn=f)
    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
