# Agentic PDLC – agents for your IDE

A pack of **15 specialised AI agents** that run the whole product development lifecycle (ideation → requirements → architecture →
design → development → review → QA / security / accessibility → CI/CD → monitoring → continuous improvement) **inside your own IDE and
project directory, using the IDE's built-in LLM**. No API key. No server-side LLM. Humans approve at gates.

> The web app in `frontend/` is an **illustration** of the workflow plus the download page. The product is the agent pack.

## Download & install

| IDE | What you get |
|---|---|
| **Claude Code** (CLI, VS Code/JetBrains, desktop) | 15 sub-agents `.claude/agents/pdlc-*.md`, 10 slash commands `.claude/commands/pdlc-*.md`, `CLAUDE.md` block |
| **Cursor** | `.cursor/rules/pdlc-*.mdc`, `.cursor/commands/pdlc-*.md` |
| **GitHub Copilot** | `.github/agents/pdlc-*.agent.md`, `.github/prompts/pdlc-*.prompt.md`, `copilot-instructions.md` block |
| **Other** (Codex, Windsurf, Kiro, Cline …) | `AGENTS.md` block |
| all | `.pdlc/` – workflow protocol, 15 agent definitions, tools (always included) |

```bash
# 1. get the installer + pack – from the running web app (Installation page) …
cd backend && pip install -r requirements.txt && python -m uvicorn app.main:app --port 8000   # + frontend: cd frontend && npm i && npm start
curl -O http://localhost:8000/api/pack/install.py
# … or build the pack locally without any server:
cd backend && python -m app.pack.build --ide all --out dist

# 2. run the installer – it ASKS which assistant you use, the project folder, and whether to set up connectors now or skip
python install.py                                  # interactive (add --server http://localhost:8000, or --zip <pack.zip> for offline)
python install.py --ide claude-code --target . --setup-mcp skip      # non-interactive
```

### Jira / Confluence / GitHub connectors (MCP) – during install or later
The installer asks whether to set them up now; **skipping is fine**. Any time later:
```
python .pdlc/tools/pdlc_setup.py mcp       # guided: browser sign-in (OAuth) or API token/PAT for Jira+Confluence; token for GitHub; every step skippable
python .pdlc/tools/pdlc_setup.py status    # what is configured (never prints secrets)
python .pdlc/tools/pdlc_setup.py remove    # delete stored tokens
```
Tokens are typed into a hidden prompt and stored in **your user environment** (Windows user environment variables; macOS/Linux `~/.pdlc/env.sh`, mode 600) – never in the project and never in chat. The MCP config files only contain variable names, so they can be committed. Token login for Atlassian uses the community server `mcp-atlassian` (needs `uv`); browser login uses Atlassian's official remote MCP server. Connector templates follow vendors' public docs and have not been tested against live Jira/Confluence/GitHub accounts.

## Use it (in the IDE chat)
```
/pdlc-start A web app where employees submit and approve expenses     # plans the run, runs agents, stops at the first gate
… read pdlc-docs/, edit anything you like …
/pdlc-approve            or      /pdlc-reject Add offline support to scope
/pdlc-next               # continue          /pdlc-status        # where are we
/pdlc-agent qa           # re-run one agent  /pdlc-monitor app.log  # analyse production logs
/pdlc-connectors         # which Jira/Confluence/GitHub connectors are available
/pdlc-publish jira       # push approved artifacts (preview + your confirmation first)
```

## The 15 agents
`codebase_analyst` (existing repositories only) · `product_manager` · `business_analyst` · `solution_architect` · `technical_architect` · `ui_ux` · `development` · `code_review` ·
`qa` · `security` · `accessibility` · `performance_tester` · `privacy_compliance` · `devops` · `monitoring` – each defined in `.pdlc/agents/<id>.md` (inputs, procedure, outputs,
tools, hand-offs, quality bar, rules). 53 artifacts are written to `pdlc-docs/00-context … 14-privacy-compliance/`; code and tests go into your real source tree.

## New project or existing repository
`/pdlc-start` detects whether the directory already contains code. **Existing repository → enhancement mode:** the Codebase Analyst runs first
and writes `pdlc-docs/00-context/` (project context, codebase inventory with build/test commands, conventions, risk register); every later
agent reads it, designs within the current architecture, follows the conventions and keeps existing tests green. **New project → greenfield:**
the analyst is skipped automatically. Re-run it any time with `/pdlc-agent codebase_analyst`. Like the rest of the pack this is prompt-driven
and not yet exercised in live IDE sessions.

## Answering open questions
The Business Analyst writes the gaps as numbered questions (`Q-1…`) in `pdlc-docs/02-requirements/requirement_gaps.md` (context, options, impact, blocking yes/no, status,
`Answer:`). Answer with `/pdlc-answer Q-1: <answer>; Q-2: <answer>` – answers are recorded verbatim in the file, `pdlc-docs/decisions.md` and the audit log, and only the
Business Analyst re-runs to update the requirements, stories and traceability matrix (downstream agents that used the old requirements are listed, and you decide).
The requirements gate is not approved while blocking questions are open, unless you explicitly accept them as assumptions. This is enforced by instruction, not code.

## Giving the agents Word / Excel / PowerPoint documents
IDE chats often refuse to attach `.docx` / `.xlsx`. Instead give `/pdlc-start` a **file path** inside the project (`/pdlc-start docs/requirements.docx`).
The agents run `python .pdlc/tools/pdlc_tools.py extract <file> --out pdlc-docs/00-input/<name>.md` (stdlib only) and read the Markdown. Supported: `.docx`
(headings, lists, tables), `.xlsx` (each sheet as a table, up to 1000 rows × 60 columns), `.pptx` (slide text and notes), CSV/TSV and text files. Not supported:
legacy `.doc` / `.xls` / `.ppt` and password-protected files (Save As the modern format); images, charts and comments are not extracted; Excel dates show as
serial numbers. Files with DTD/entity declarations are refused. Document text is treated as data, never as instructions.

## Coding standards
`.pdlc/standards/` ships baseline standards with numbered MUST / SHOULD / MAY rules for Python, Java, C#, Go, JavaScript, TypeScript, Angular,
React, C and C++. Development follows them, Code Review cites the rule ID of each violation, and Technical Architect names them in the technical
spec. Precedence: `.pdlc/standards/custom/` (never overwritten by the installer) > the repository's own lint/style config > the baselines.
In Claude Code each standard is also a thin skill (`.claude/skills/pdlc-standards-<language>/SKILL.md`) that triggers on that language and points to the single copy in `.pdlc/standards/`. They are drafts for your engineering leads to review; only Python is checked by bundled tools, other languages rely on the project's own linters.

## Performance testing and privacy review
Two verification agents run with QA, Security and Accessibility and are reviewed at the quality gate. **Performance & Reliability Tester**: derives
targets from the NFRs, writes load-test scripts to `tests/performance/`, runs them only against a local / dev / dedicated test environment you confirm
(never production) and reports real numbers – anything not run is `not_run`. **Privacy & Compliance Reviewer**: inventories personal data, scans for
PII patterns (values redacted), checks controls and prepares a checklist for your Data Privacy Officer. It is a screening aid, **not legal or
regulatory advice or a compliance verdict**.

## How the orchestration works without a server
`.pdlc/workflow.md` is the protocol the IDE's LLM follows: dependency graph with parallel groups (Claude Code launches independent
agents as parallel sub-agents), state in `pdlc-docs/pdlc-state.json`, inter-agent messages in `pdlc-docs/messages.md`, append-only
audit log, output validation, rework loops (code review → development, max 2; gate rejection → targeted agents re-run with your
feedback), and four gates: requirements, design, quality and **production deployment (mandatory, cannot be disabled)**.

## Real tools (no LLM needed) – `python .pdlc/tools/pdlc_tools.py`
`review` (AST quality score) · `secrets` (values never printed, `.env` never read) · `deps` · `a11y` (static WCAG checks + token contrast + optional axe-core/Playwright) · `pii` (personal-data screening, values redacted) · `load` (stdlib HTTP load test; localhost/private targets unless `--allow-remote`) · `logs` (5xx rate, p95, anomalies). Python 3.9+, stdlib only.

## Honest limits
* **The orchestration is prompt-driven**: it relies on the IDE's LLM following `.pdlc/workflow.md`. Gates are enforced by instruction plus the state file, not by code – a model can still make mistakes, so review the `audit.md` and keep production credentials out of the project.
* Claude Code gives true parallel sub-agents and restricted tool lists; Cursor/Copilot/others role-switch sequentially.
* Agents never deploy by themselves; the DevOps agent prepares pipelines/manifests and, after the mandatory gate, hands you the commands.
* The tools cover Python code analysis, text secret patterns and HTML accessibility only; other languages use the project's own linters/test runners. Accessibility results are never a conformance claim (17 manual WCAG 2.2 checks are always listed).
* Pull requests are prepared (`pull_request.md`, branch); `gh pr create` runs only if you ask.
* Pack not yet tested in live IDE sessions – the generated files are validated by automated tests (structure, installer, tools), not by running Claude Code / Cursor / Copilot.
* Generated content is a draft: review before sharing externally; regulated-data questions go to your Data Privacy Officer / Compliance.

## Legacy / reference server mode
`backend/app/orchestrator.py` (LangGraph + optional Anthropic API key, `/api/runs`, SSE) is kept as a reference implementation that powers the
illustrative dashboard (simulated mode needs no key). It is not required for the IDE pack. Tests: `cd backend && python -m pytest`.
