import json

import subprocess

import sys

import zipfile

import io

from pathlib import Path



import pytest

from fastapi.testclient import TestClient



from app.agents.specs import AGENTS, PACK_AGENTS

from app.main import app

from app.pack import build



INSTALL = Path(build.HERE / "install.py")





def test_all_agents_in_every_ide():

    for ide, expect in [("claude-code", ".claude/agents/pdlc-{d}.md"), ("cursor", ".cursor/rules/pdlc-{d}.mdc"), ("copilot", ".github/agents/pdlc-{d}.agent.md")]:

        files = build.build_files(ide)

        for a in PACK_AGENTS:

            assert expect.format(d=a.replace("_", "-")) in files, (ide, a)

            assert f".pdlc/agents/{a}.md" in files

    std = build.build_files("all")
    for p_ in (".claude/commands/pdlc-answer.md", ".cursor/commands/pdlc-answer.md", ".github/prompts/pdlc-answer.prompt.md"):
        assert p_ in std and "Q-" in std[p_] and "business_analyst" in std[p_], p_
    assert "### Q-1" in std[".pdlc/agents/business_analyst.md"] and "/pdlc-answer" in std[".pdlc/agents/business_analyst.md"] and "5a" in std[".pdlc/workflow.md"]
    assert "Open questions check" in std[".claude/commands/pdlc-approve.md"]
    langs = ["python", "java", "csharp", "go", "javascript", "typescript", "angular", "react", "c", "cpp"]
    for l in langs:
        assert f".pdlc/standards/{l}.md" in std and "MUST" in std[f".pdlc/standards/{l}.md"], l
    cl = build.build_files("claude-code")
    for l in langs:
        sk = cl[f".claude/skills/pdlc-standards-{l}/SKILL.md"]
        assert sk.startswith("---\nname: pdlc-standards-" + l) and f".pdlc/standards/{l}.md" in sk and "custom" in sk
    for a_ in ("performance_tester", "privacy_compliance"):
        assert f".pdlc/agents/{a_}.md" in std and ".claude/agents/pdlc-" + a_.replace("_", "-") + ".md" in build.build_files("claude-code")
    wf = std[".pdlc/workflow.md"]
    assert "performance_tester ‖ privacy_compliance" in wf and "not legal" in std[".pdlc/agents/privacy_compliance.md"].lower() and "production" in std[".pdlc/agents/performance_tester.md"].lower()
    assert ".pdlc/standards/README.md" in std and ".pdlc/standards/custom/README.md" in std
    assert ".pdlc/standards/" in std[".pdlc/agents/code_review.md"] and ".pdlc/standards/" in std[".pdlc/agents/development.md"]
    assert len(AGENTS) == 12 and len(PACK_AGENTS) == 15 and PACK_AGENTS['product_manager'].depends_on == ('codebase_analyst',)

    cc = build.build_files("claude-code")

    for n in ("start", "next", "status", "approve", "reject", "agent", "monitor", "publish"):

        assert f".claude/commands/pdlc-{n}.md" in cc

    assert cc[".claude/commands/pdlc-reject.md"].count("$ARGUMENTS") >= 1

    assert cc[".claude/agents/pdlc-qa.md"].startswith("---\nname: pdlc-qa\n")

    assert "Edit" not in cc[".claude/agents/pdlc-security.md"].split("---")[1]

    assert "production_deploy" in cc[".pdlc/workflow.md"] and "{{" not in cc[".pdlc/workflow.md"]

    assert "Never deploy" in cc[".pdlc/agents/devops.md"]

    assert "Integrations" in cc[".pdlc/agents/business_analyst.md"] and "Jira" in cc[".pdlc/agents/business_analyst.md"]

    assert "workflow.md" in cc[".pdlc/agents/qa.md"] and "{{" not in cc[".pdlc/workflow.md"]
    assert "Read freely, write only with confirmation" in cc[".pdlc/workflow.md"]
    import json as _j

    assert "atlassian" in _j.loads(cc[".mcp.json"])["mcpServers"] and "${GITHUB_PERSONAL_ACCESS_TOKEN}" in cc[".mcp.json"]

    assert "github_token" in build.build_files("copilot")[".vscode/mcp.json"] and ".cursor/mcp.json" in build.build_files("cursor")





def test_api_downloads():

    with TestClient(app) as c:

        info = c.get("/api/pack").json()

        assert len(info["agents"]) == 15 and {i["id"] for i in info["ides"]} >= {"claude-code", "cursor", "copilot", "generic", "all"}

        r = c.get("/api/pack/claude-code.zip")

        assert r.status_code == 200 and r.headers["content-type"] == "application/zip"

        names = zipfile.ZipFile(io.BytesIO(r.content)).namelist()

        assert ".claude/agents/pdlc-product-manager.md" in names and ".pdlc/tools/pdlc_tools.py" in names

        assert c.get("/api/pack/nope.zip").status_code == 404

        assert "argparse" in c.get("/api/pack/install.py").text





def run(*args, cwd=None):

    return subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, encoding="utf-8", cwd=cwd, stdin=subprocess.DEVNULL)





def test_installer_merge_and_tools(tmp_path):

    z = tmp_path / "pack.zip"

    z.write_bytes(build.build_zip("claude-code"))

    proj = tmp_path / "proj"

    proj.mkdir()

    (proj / "CLAUDE.md").write_text("# My rules\nkeep me\n")

    (proj / "app.py").write_text('def f(x=[]):\n    eval(x)\n    password = "abcdefghijklmnop1234"\n')

    (proj / ".env").write_text("SECRET_TOKEN=do-not-read-this-value-12345\n")

    r = run(INSTALL, "--ide", "claude-code", "--target", proj, "--zip", z)

    assert r.returncode == 0, r.stderr

    md = (proj / "CLAUDE.md").read_text()

    assert "keep me" in md and "Agentic PDLC" in md

    run(INSTALL, "--ide", "claude-code", "--target", proj, "--zip", z)       # idempotent: block replaced, not duplicated

    assert (proj / "CLAUDE.md").read_text().count("PDLC:BEGIN") == 1

    # MCP config merge keeps the user's own servers

    (proj / ".mcp.json").write_text(json.dumps({"mcpServers": {"mine": {"url": "https://example.test"}}}))

    run(INSTALL, "--ide", "claude-code", "--target", proj, "--zip", z)

    servers = json.loads((proj / ".mcp.json").read_text())["mcpServers"]

    assert {"mine", "atlassian", "github"} <= set(servers)

    nomcp = tmp_path / "nomcp"; nomcp.mkdir()

    run(INSTALL, "--ide", "claude-code", "--target", nomcp, "--zip", z, "--no-mcp")

    assert not (nomcp / ".mcp.json").exists() and (nomcp / ".pdlc/workflow.md").exists()

    # existing differing file is not overwritten without --force

    f = proj / ".claude/commands/pdlc-next.md"

    f.write_text("custom")

    assert "skipped" in run(INSTALL, "--ide", "claude-code", "--target", proj, "--zip", z).stdout and f.read_text() == "custom"

    run(INSTALL, "--ide", "claude-code", "--target", proj, "--zip", z, "--force")

    assert f.read_text() != "custom"

    # path traversal refused

    bad = tmp_path / "bad.zip"

    with zipfile.ZipFile(bad, "w") as zz:

        zz.writestr("../evil.txt", "x")

    assert run(INSTALL, "--ide", "claude-code", "--target", proj, "--zip", bad).returncode != 0

    assert not (tmp_path / "evil.txt").exists()



    tool = proj / ".pdlc/tools/pdlc_tools.py"

    rev = json.loads(run(tool, "review", ".", cwd=proj).stdout)

    assert {"mutable-default", "dangerous-call", "secret-detected"} <= {f["rule"] for f in rev["findings"]}

    (proj / "users.py").write_text('class User:\n    email: str\n    passport_number: str\nlog.info("login " + email)\nCARD = "4111 1111 1111 1111"\n')
    pii = run(tool, "pii", ".", cwd=proj)
    pj = json.loads(pii.stdout)
    assert {"personal-data-field", "pii-in-log", "card-literal"} <= {f["rule"] for f in pj["findings"]}
    assert "4111" not in pii.stdout and "passport_number" in pii.stdout  # values redacted, field names reported
    # Word / Excel / PowerPoint extraction (the IDE chat may refuse these attachments; the pack reads them from disk)
    WNS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    with zipfile.ZipFile(proj / "req.docx", "w") as zd:
        zd.writestr("word/document.xml", f'<w:document {WNS}><w:body><w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Goals</w:t></w:r></w:p>'
                    '<w:p><w:r><w:t>Faster onboarding</w:t></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>ID</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>Need</w:t></w:r></w:p></w:tc></w:tr>'
                    '<w:tr><w:tc><w:p><w:r><w:t>R1</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>Export to PDF</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>')
    with zipfile.ZipFile(proj / "data.xlsx", "w") as zx:
        zx.writestr("xl/workbook.xml", '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Users" sheetId="1" r:id="rId1"/></sheets></workbook>')
        zx.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>')
        zx.writestr("xl/sharedStrings.xml", '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><si><t>Name</t></si><si><t>Role</t></si><si><t>Ana</t></si></sst>')
        zx.writestr("xl/worksheets/sheet1.xml", '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row><row r="2"><c r="A2" t="s"><v>2</v></c><c r="B2"><v>42</v></c></row></sheetData></worksheet>')
    ex = run(tool, "extract", "req.docx", "--out", "pdlc-docs/00-input/req.md", cwd=proj)
    assert ex.returncode == 0 and json.loads(ex.stdout)["written_to"]
    md = (proj / "pdlc-docs/00-input/req.md").read_text(encoding="utf-8")
    assert "# Goals" in md and "Faster onboarding" in md and "| R1 | Export to PDF |" in md
    xs = json.loads(run(tool, "extract", "data.xlsx", cwd=proj).stdout)["markdown"]
    assert "## Sheet: Users" in xs and "| Ana | 42 |" in xs
    (proj / "old.doc").write_bytes(b"\xd0\xcf\x11\xe0" + b"0" * 20)
    bad = run(tool, "extract", "old.doc", cwd=proj)
    assert bad.returncode != 0 and "Save As" in bad.stdout
    with zipfile.ZipFile(proj / "evil.docx", "w") as ze:
        ze.writestr("word/document.xml", '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><w:document ' + WNS + '><w:body/></w:document>')
    assert "unsafe XML" in run(tool, "extract", "evil.docx", cwd=proj).stdout
    # load tool: refuses non-local targets, runs against a local server
    assert "refusing" in json.loads(run(tool, "load", "http://8.8.8.8/", "--duration", "1", cwd=proj).stdout)["error"]
    import http.server, threading
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200); self.end_headers(); self.wfile.write(b"ok")
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        ld = json.loads(run(tool, "load", f"http://127.0.0.1:{srv.server_port}/", "--users", "3", "--duration", "1", "--max-error-pct", "1", cwd=proj).stdout)
    finally:
        srv.shutdown()
    assert ld["requests"] > 0 and ld["error_rate_pct"] == 0 and ld["checks"][0]["passed"] and "p95" in ld["latency_ms"]
    sec = run(tool, "secrets", ".", cwd=proj)

    assert "do-not-read-this-value" not in sec.stdout and "abcdefghijklmnop1234" not in sec.stdout

    assert any("secret file" in s for s in json.loads(sec.stdout)["skipped"])

    (proj / "t.html").write_text("<html><body><img src=x></body></html>")

    a11y = json.loads(run(tool, "a11y", "t.html", cwd=proj).stdout)

    assert any(d["criterion"] == "1.1.1" for d in a11y["automated_static"]) and a11y["manual_required"]

    (proj / "app.log").write_text("2026-01-01 ERROR POST /x status=500 latency=900ms TimeoutError\n2026-01-01 ERROR POST /x status=500 latency=800ms TimeoutError\n")

    assert json.loads(run(tool, "logs", "app.log", cwd=proj).stdout)["anomalies"]



def _setup(tmp_path, stdin, *args, home=None):
    import os
    env = {**os.environ, "PDLC_HOME": str(home or tmp_path / "home"), "PDLC_ALLOW_PIPED": "1", "PYTHONIOENCODING": "utf-8"}
    tool = tmp_path / "proj/.pdlc/tools/pdlc_setup.py"
    return subprocess.run([sys.executable, str(tool), *args, "--target", str(tmp_path / "proj")] if args[0] != "mcp" else [sys.executable, str(tool), "mcp", "--target", str(tmp_path / "proj")],
                          input=stdin, capture_output=True, text=True, encoding="utf-8", env=env)


def test_interactive_installer_and_connector_setup(tmp_path):
    z = tmp_path / "pack.zip"
    z.write_bytes(build.build_zip("all"))
    proj = tmp_path / "proj"
    proj.mkdir()
    # 1) non-interactive install defaults to SKIPPING connector setup
    r = run(INSTALL, "--ide", "all", "--target", proj, "--zip", z)
    assert r.returncode == 0 and "Connector setup skipped" in r.stdout and "NOT offered" in r.stdout and (proj / ".pdlc/tools/pdlc_setup.py").exists()
    assert "${JIRA_API_TOKEN}" not in (proj / ".mcp.json").read_text()
    # 2) status before setup, nothing stored
    st = _setup(tmp_path, "", "status")
    assert st.returncode == 0 and "browser OAuth" in st.stdout
    # 3) full token setup (answers piped): Atlassian token/Cloud/both, GitHub token
    answers = "\n".join(["2", "1", "1", "https://x.atlassian.net", "me@example.com", "JIRATOKEN-SECRET-123", "https://x.atlassian.net/wiki", "", "CONFTOKEN-SECRET-456", "n",
                         "1", "GHTOKEN-SECRET-789", "n"]) + "\n"
    r = _setup(tmp_path, answers, "mcp")
    assert r.returncode == 0, r.stderr + r.stdout
    secrets = ["JIRATOKEN-SECRET-123", "CONFTOKEN-SECRET-456", "GHTOKEN-SECRET-789"]
    assert not any(sx in r.stdout + r.stderr for sx in secrets)                     # never echoed
    for f in proj.rglob("*"):                                                        # never written into the project
        if f.is_file():
            assert not any(sx in f.read_text(encoding="utf-8", errors="ignore") for sx in secrets), f
    envsh = (tmp_path / "home/env.sh").read_text()
    assert all(sx in envsh for sx in secrets) and "JIRA_USERNAME" in envsh
    mcp = json.loads((proj / ".mcp.json").read_text())["mcpServers"]
    assert mcp["atlassian"]["command"] == "uvx" and mcp["atlassian"]["env"]["JIRA_API_TOKEN"] == "${JIRA_API_TOKEN}"
    cur = json.loads((proj / ".cursor/mcp.json").read_text())["mcpServers"]["atlassian"]
    assert cur["env"]["CONFLUENCE_API_TOKEN"] == "${env:CONFLUENCE_API_TOKEN}"
    vs = json.loads((proj / ".vscode/mcp.json").read_text())
    assert vs["servers"]["github"]["headers"]["Authorization"] == "Bearer ${env:GITHUB_PERSONAL_ACCESS_TOKEN}" and "inputs" not in vs
    st = _setup(tmp_path, "", "status")
    assert "token (mcp-atlassian)" in st.stdout and "GitHub          : token set" in st.stdout and not any(sx in st.stdout for sx in secrets)
    # 4) remove
    rm = _setup(tmp_path, "y\n", "remove")
    assert "Removed" in rm.stdout and "SECRET" not in (tmp_path / "home/env.sh").read_text()


def test_connector_setup_can_be_skipped(tmp_path):
    z = tmp_path / "pack.zip"
    z.write_bytes(build.build_zip("claude-code"))
    proj = tmp_path / "proj"
    proj.mkdir()
    run(INSTALL, "--ide", "claude-code", "--target", proj, "--zip", z)
    before = (proj / ".mcp.json").read_text()
    r = _setup(tmp_path, "3\n2\n", "mcp")               # Atlassian: skip, GitHub: skip
    assert r.returncode == 0 and "skipped" in r.stdout.lower()
    assert (proj / ".mcp.json").read_text() == before and not (tmp_path / "home/env.sh").exists()
    assert "pdlc_setup.py mcp" in r.stdout              # tells the user how to do it later
