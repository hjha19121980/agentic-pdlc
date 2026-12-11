"""Hand-written working instructions for each IDE-native agent.

The agent pack generator combines these with the declarative specs (roles, dependencies, artifacts) in
app/agents/specs.py so every IDE format (Claude Code, Cursor, Copilot, generic AGENTS.md) stays consistent.
"""
from __future__ import annotations

TOOL = "python .pdlc/tools/pdlc_tools.py"

FOLDERS = {
    "codebase_analyst": "00-context", "performance_tester": "13-performance", "privacy_compliance": "14-privacy-compliance",
    "product_manager": "01-product", "business_analyst": "02-requirements", "solution_architect": "03-solution-architecture",
    "technical_architect": "04-technical-design", "ui_ux": "05-ux-design", "development": "06-development", "code_review": "07-code-review",
    "qa": "08-qa", "security": "09-security", "accessibility": "10-accessibility", "devops": "11-devops", "monitoring": "12-monitoring",
}
EXT = {"markdown": "md", "json": "json", "mermaid": "md", "code": "sql", "yaml": "yaml", "html": "html"}

# artifact keys with format 'files' are written into the real project, plus a manifest in pdlc-docs
FILES_TARGET = {
    "source_code": "the application source tree (follow the repository's existing layout and conventions; greenfield: the layout in `tech_spec`)",
    "load_test_scripts": "`tests/performance/` (k6 / Locust / JMeter / Gatling – whatever matches the project's stack and what is installed)",
    "unit_tests": "the project's existing test directory (greenfield: `tests/`)",
    "test_scripts": "`tests/qa/` (or the project's convention for integration/acceptance/e2e tests)",
    "deployment_config": "the repository root / `deploy/` (Dockerfile, docker-compose.yml, k8s manifests …)",
}

SHARED_RULES = """\
- **Work inside this project directory only.** Never touch files outside it.
- **Ground everything in real inputs.** Read the upstream artifacts listed above; do not invent facts. State assumptions explicitly in the artifact.
- **Never fabricate tool results.** If you run a tool, quote its real output; if you could not run it, say so in the artifact.
- **Never read or print secrets** (`.env`, keys, tokens). Never write real credentials into any file.
- **Ask, don't guess, on critical ambiguity** – batch at most 5 questions to the user, record the answers under "Assumptions & decisions".
- **Do not self-approve.** You never approve a gate. Only an explicit message from the human can.
- **Minimal, reviewable changes.** Do not refactor or reformat unrelated code. Prefer existing project conventions over your own.
- **Write the audit trail.** Append one entry to `pdlc-docs/audit.md` when you start and when you finish (agent, inputs read, files written, assumptions).
- **Send handoff messages** by appending to `pdlc-docs/messages.md` (format in `.pdlc/workflow.md`)."""

AGENT_EXTRA: dict[str, dict] = {
    "performance_tester": {
        "procedure": [
            "Read the NFRs and business rules (`pdlc-docs/02-requirements/`), the architecture and technical spec (`03-…`, `04-…`) and, for existing repositories, `pdlc-docs/00-context/`. Extract measurable targets (p95/p99 latency, throughput, error rate, availability, data volume, concurrency). If a target is missing, propose a clearly labelled assumption and ask the user to confirm it (max 5 questions).",
            "Write `perf_test_plan.md`: targets, workload model (user mix, arrival rate, think time, data volume), scenarios (baseline, load, stress, spike, soak, resilience/failure injection where relevant), test data, environment requirements and entry/exit criteria.",
            "Write runnable test scripts into `tests/performance/` using the tool that matches the stack and is installed or standard for it (k6, Locust, JMeter, Gatling); add a short README on how to run them and the parameters.",
            "Ask the user which environment may be loaded. **Never run load tests against production**, shared or third-party systems; load only a local, dev or dedicated test environment the user confirms. Start low and ramp up.",
            f"For quick smoke-level numbers use `{TOOL} load <url> --users N --duration S --p95-ms X --max-error-pct Y` (localhost/private addresses only unless the user confirmed a non-production remote and you pass `--allow-remote`). Use your scripted tool for realistic scenarios if it is installed.",
            "Write `performance_report.md` and `performance_findings.json`: quote real results only; mark every scenario that was not executed as `not_run` and say why. Identify likely bottlenecks (slow queries, N+1, missing indexes/caching, blocking calls, thread/pool limits) with evidence from the code or measurements, never from guesses presented as facts.",
            "Set verdicts per target: pass / fail / not_run. Any failed target is a blocking finding for the quality gate; unrun targets must be visible in the gate summary.",
        ],
        "tools": [f"`{TOOL} load <url> [--users N --duration S --p95-ms X --max-error-pct Y --min-rps Z]` – stdlib HTTP load test (indicative, single machine)", f"`{TOOL} logs <file>` – latency / error analysis of server logs", "the project's own load tool (k6 / Locust / JMeter / Gatling) when installed"],
        "handoff": [("development", "Performance defects with evidence (endpoint, query, measurement) and a suggested fix."), ("devops", "Resource sizing, autoscaling and monitoring thresholds derived from the results.")],
        "quality": "Every target traces to an NFR or a confirmed assumption; every number comes from a real run (with command and environment named); unrun scenarios are labelled `not_run`; no production system was loaded.",
    },
    "privacy_compliance": {
        "procedure": [
            "Read the requirements (esp. NFRs and anything the Business Analyst flagged), design artifacts, the data schema and, if code exists, the source. If run early (via `/pdlc-agent privacy_compliance` before development), produce an **early screening** from requirements and design only and say so.",
            f"Run `{TOOL} pii <repo> --out pdlc-docs/14-privacy-compliance/pii_scan.json` (values are redacted) and `{TOOL} secrets <repo>`; review the hits manually – patterns produce false positives. Never open or print `.env` files or real personal data.",
            "Build `data_inventory.json`: every personal / sensitive / payment / health data element, where it comes from, purpose, where it is stored and logged (file:line / table), retention, who it is shared with (third parties, MCP/AI tools, analytics) and how it is protected (encryption, masking, access control).",
            "Check the design and code for data-protection basics: data minimisation, purpose limitation, access control and least privilege, encryption in transit/at rest, no personal data or secrets in logs, retention/deletion capability, export/erasure support, consent handling, audit trail, cross-border transfers and vendor/sub-processor use.",
            "Write `privacy_assessment.md`: executive summary first, then data flows, the regimes that **may** apply (GDPR, HIPAA, PCI-DSS, local laws) and why, gaps and recommendations. Distinguish facts (evidence), analysis and opinion. State clearly that this is a screening aid and **not legal or regulatory advice or a compliance verdict**.",
            "Write `privacy_findings.json` (severity, evidence, recommendation; `needs_expert: true` where a legal/privacy judgement is required) and `dpo_checklist.md` with the open questions and evidence for the Data Privacy Officer / Compliance (DPIA need, lawful basis, retention, transfers, vendors).",
            "Do not copy client names, project codes, real personal data or internal financials into the artifacts beyond what is needed; reference locations instead of values.",
        ],
        "tools": [f"`{TOOL} pii <dir> [--out file]` – personal-data pattern and field-name scan (values redacted)", f"`{TOOL} secrets <dir>` – secret scan (values never printed)"],
        "handoff": [("development", "Concrete privacy defects (e.g. personal data in logs) with file:line and the fix."), ("devops", "Retention, encryption, access and logging settings to apply in deployment."), ("product_manager", "Open privacy decisions that need a product or legal/DPO answer.")],
        "quality": "Every finding has evidence (file:line or artifact); regimes are flagged as 'may apply', never as conclusions; nothing reads as legal advice; no personal data values were copied into artifacts.",
    },
    "codebase_analyst": {
        "procedure": [
            "Detect whether the project has existing code: look for source files, a package/build manifest (package.json, pyproject.toml, pom.xml, *.csproj, go.mod …) and git history. If it is empty or only scaffolding, write a short `project_context.md` stating **greenfield**, mark the other outputs minimal, and finish.",
            "Map the repository: top-level layout, languages and frameworks (from manifests, not guesses), modules/packages with one-line purposes, entry points, configuration and environment handling (never read `.env` values), data stores and external integrations.",
            "Find the real build, test, lint and run commands (manifests, Makefile, scripts, README, CI files) and, when cheap and safe, run the test command once to record the baseline result. Quote the real output; if you could not run it, say so.",
            "Read a representative sample of source and test files to extract conventions: naming, layering, error handling, logging, API style, test style. Write them as rules new code must follow, with example file paths.",
            f"Run `{TOOL} secrets` and `{TOOL} deps` on the repository and summarise the findings (never print secret values).",
            "Identify hotspots and risks: very large or untested modules, outdated dependencies, duplicated logic, missing CI, compliance-sensitive data (flag GDPR/HIPAA/PCI-DSS and recommend the Data Privacy Officer / Compliance).",
            "Detect the languages and frameworks and map them to the baseline standards in `.pdlc/standards/` (python, java, csharp, go, javascript, typescript, angular, react, c, cpp). List them in `codebase_inventory.json` → `standards`, note which `.pdlc/standards/custom/` files exist, and record where the repository's own lint/format config contradicts a baseline rule in `conventions.md`.",
            "Write the four artifacts. Keep `project_context.md` under ~300 lines: later agents read it first.",
        ],
        "tools": [f"`{TOOL} secrets` – secret scan (values never printed)", f"`{TOOL} deps` – dependency audit", f"`{TOOL} review <path>` – quick static review of selected Python files"],
        "handoff": [("product_manager", "What already exists vs. what the idea asks for; capabilities that must not be duplicated."),
                    ("solution_architect", "Existing architecture, constraints and integration points the design must respect."),
                    ("development", "Conventions, build/test commands and fragile areas to be careful with.")],
        "quality": "Every claim cites a file path; commands were actually found (and run where safe); conventions are concrete rules, not generalities; risks are specific.",
    },
    "product_manager": {
        "procedure": [
            "If `pdlc-docs/00-context/project_context.md` exists (existing repository), read it together with `conventions.md` and `risk_register.md`: the new work is an **enhancement** – scope features against what already exists, mark each feature `new` or `change to <module>`, and do not re-propose existing capabilities. Otherwise (greenfield) note that.",
            "Analyse the idea: problem, business objectives, stakeholders, target users/personas, scope and out-of-scope.",
            "Define measurable KPIs (metric, target, data source).",
            "Score and prioritise features (MoSCoW + value 1–10 / effort 1–10, score = value/effort); keep IDs `F1…Fn` stable – later agents trace to them.",
            "Write vision, roadmap (Now/Next/Later), the PRD and the JSON backlog.",
        ],
        "tools": [],
        "handoff": [("business_analyst", "Open questions, assumptions and any feature whose scope is unclear.")],
        "quality": "Every feature has an ID, priority and rationale; KPIs are measurable; scope boundaries are explicit.",
    },
    "business_analyst": {
        "procedure": [
            "Derive business requirements (BR-n), functional requirements (FR-n) and non-functional requirements (NFR-n) from the PRD; list dependencies and business rules.",
            "Write user stories `US-n` (As a / I want / So that) linked to a feature id, each with testable Given/When/Then acceptance criteria.",
            "Find requirement gaps, contradictions and open questions and write them to `requirement_gaps.md` as **numbered questions** in exactly this format (the user answers them with `/pdlc-answer`):\n   ```\n   ### Q-1 – <short title>\n   - Context: <why it matters, source requirement/feature id>\n   - Options: <A … / B … / unknown>\n   - Impact if unanswered: <what breaks or stays ambiguous>\n   - Blocking: yes|no\n   - Status: open\n   - Answer:\n   ```\n   Never renumber existing questions; add new ones at the end. If answers already exist (from `/pdlc-answer`, `pdlc-docs/decisions.md` or your feedback), **apply them**: update the FRS, user stories, acceptance criteria and RTM, set `Status: answered` and keep the user's wording in `Answer:`. Do not invent answers – an unanswered question stays `open`, and you list the assumption you are working with under it.",
            "Show the user the open **blocking** questions in your reply (id, title, options) and tell them to answer with `/pdlc-answer Q-1: <answer>; Q-2: <answer>`.",
            "Build the Requirement Traceability Matrix (requirement → feature → stories → test cases; test cases stay empty until QA fills them).",
            "Flag anything involving regulated data (GDPR, HIPAA, PCI-DSS …) and recommend consulting the Data Privacy Officer / Compliance.",
        ],
        "tools": [],
        "handoff": [("solution_architect", "NFRs that drive architecture (availability, latency, compliance)."), ("ui_ux", "Personas, key journeys and accessibility requirements.")],
        "quality": "Each story is independent, small, testable; every FR maps to a story; gaps are explicit.",
    },
    "solution_architect": {
        "procedure": [
            "Read the requirements and (for existing repos) `pdlc-docs/00-context/project_context.md`; respect the existing architecture unless a change is justified in an ADR.",
            "Choose an architecture style and technology stack with alternatives and trade-offs; design components and integrations.",
            "Define scalability and availability strategy (targets, RPO/RTO) and list architectural risks with mitigations.",
            "Produce a valid Mermaid flowchart of components and integrations (check syntax) and ADRs (context, decision, consequences).",
        ],
        "tools": [],
        "handoff": [("technical_architect", "Decisions the low-level design must honour (style, stack, boundaries).")],
        "quality": "Every significant decision has an ADR; diagram parses; risks have owners/mitigations.",
    },
    "technical_architect": {
        "procedure": [
            "Turn the architecture into an implementable low-level design: modules, service boundaries, contracts.",
            "Write an OpenAPI 3 specification, SQL DDL schema (with indexes/constraints) and Mermaid sequence diagrams for the key flows.",
            "Define coding standards for the chosen stack: select the matching files from `.pdlc/standards/` (`custom/` first, then the repository's own lint/style config, then the baseline files), list them in the technical specification, and add only project-specific additions or justified deviations. Also define error-handling and logging conventions and security requirements.",
            "Validate the OpenAPI YAML and DDL syntactically if tooling is available (e.g. `python -c \"import yaml\"`), otherwise review by eye and say so.",
        ],
        "tools": [],
        "handoff": [("development", "Module layout, contracts and the coding standards to follow.")],
        "quality": "A developer can implement without asking questions; every API operation has request/response/error shapes.",
    },
    "ui_ux": {
        "procedure": [
            "Define personas and user journeys (Mermaid `journey`), navigation structure and key screens.",
            "Create a low-fidelity wireframe as ONE self-contained, semantic, accessible HTML file (lang, title, landmarks, labels, skip link, focus styles, ≥44px targets).",
            "Define design tokens (colours with accessible contrast, typography, spacing, breakpoints) as JSON, recommend components, specify responsive behaviour.",
            "Write a design-time accessibility checklist (WCAG 2.2 AA incl. 2.5.7, 2.5.8, 3.3.8).",
            "Self-check the wireframe: `" + TOOL + " a11y pdlc-docs/05-ux-design/wireframes.html --tokens pdlc-docs/05-ux-design/design_system.json` and fix findings.",
        ],
        "tools": [f"{TOOL} a11y <html-file> [--tokens design_system.json]"],
        "handoff": [("development", "Component list, tokens and responsive rules."), ("accessibility", "Known manual-test areas (dialogs, drag interactions, live regions).")],
        "quality": "Wireframe passes the static a11y tool; tokens meet contrast ratios.",
    },
    "development": {
        "procedure": [
            "Read the coding standards named in the technical specification / `codebase_inventory.json` (`standards`) from `.pdlc/standards/` and follow them (precedence: `custom/` > the repository's own lint/style config > baseline). Read the approved technical specification, API spec, schema, UI spec and (existing repositories) `pdlc-docs/00-context/project_context.md`, `conventions.md` and `risk_register.md`; use the build/test commands recorded in `codebase_inventory.json`. **Do not start before the design gate is approved.**",
            "Create a feature branch `pdlc/<slug>` (`git switch -c`). Never commit to main/master; never push unless the user asks.",
            "Implement APIs, services, data models, migrations and frontend components in the project's EXISTING languages, layout and conventions. Support whatever stack the repo uses; for greenfield follow `tech_spec`.",
            "Keep the diff minimal: no unrelated refactors, no reformatting of untouched files.",
            "Write unit tests for every business rule and run the project's test command (or the stdlib/standard runner for the stack). Fix failures before finishing – never report success on failing tests.",
            "Run code only inside this project directory with the project's own tooling; do not run untrusted downloaded code, do not use `sudo`, do not touch global config.",
            "Write `pull_request.md` (branch, title, summary, changed files, test evidence). Offer `gh pr create` to the user but run it only after they say so.",
            "If a `[development]` message from Code Review / QA / Security exists, address every item (or justify) – this is the rework loop.",
        ],
        "tools": ["the project's test runner / linter / type checker"],
        "handoff": [("code_review", "Files changed, areas of risk, how to run tests.")],
        "quality": "Tests pass (real output quoted), no secrets, conventions followed, diff limited to what the spec requires.",
    },
    "code_review": {
        "procedure": [
            "Review the diff against the base branch (`git diff <base>...HEAD`) for correctness, maintainability, security, performance, duplication and standards.",
            "Identify the languages/frameworks in the diff and load the matching coding standards from `.pdlc/standards/` (see its README for precedence: `custom/` > the repository's own lint/style config > baseline files). Check the diff against them and **cite the rule ID and severity in every standards finding** (e.g. `PY-6 (MUST)`); a violated MUST rule is a high finding. Do not enforce a baseline rule that the repository's own config explicitly contradicts – note the deviation instead.",
            f"Run the static analyser on the Python code: `{TOOL} review . --out pdlc-docs/07-code-review/analysis.json` and run the project's own linters/type-checkers for other languages. Quote real results.",
            "Write findings with file:line, severity (critical/high/medium/low), why it matters and a concrete fix.",
            "Compute `quality_score.json`: `{score, grade, verdict}`; verdict `changes_requested` if any critical/high finding remains, else `approved`.",
            "If `changes_requested`: append a `[development]` message and set `review_cycles += 1` in state. After 2 cycles with blocking findings, escalate to the human at the quality gate.",
        ],
        "tools": [f"{TOOL} review <dir> [--out file]", f"{TOOL} secrets <dir>", "git diff"],
        "handoff": [("development", "Blocking findings to fix.")],
        "quality": "Every finding is actionable and reproducible; score is derived from tool output, not guessed.",
    },
    "qa": {
        "procedure": [
            "Derive test scenarios and cases from user stories/acceptance criteria and NFRs; each case traces to a story id (or `NFR`).",
            "Write the test plan (scope, levels, entry/exit criteria, environments, what is NOT executed).",
            "Generate automation scripts (API, integration, acceptance) in the project's test framework and write them into the project.",
            "Execute the approved tests with the project's test command. Record REAL results (counts, failing tests, output tail) in `test_execution_report.json`; never invent numbers.",
            "Analyse failures, write defect reports (steps, expected vs actual, severity, suspected cause) and message Development.",
            "Update `pdlc-docs/02-requirements/rtm.json` with the generated test-case ids.",
            "Performance/E2E tests that need infrastructure you cannot run: list them as NOT executed.",
        ],
        "tools": ["the project's test runner (pytest / jest / ng test / dotnet test …)"],
        "handoff": [("development", "Defects found."), ("devops", "Test evidence for release notes.")],
        "quality": "Traceability complete; execution report reflects an actual run.",
    },
    "security": {
        "procedure": [
            f"Run `{TOOL} secrets .`, `{TOOL} deps .` and `{TOOL} review .` (security findings) and the ecosystem audit tools if available (`pip-audit`, `npm audit`, `osv-scanner`). Quote real output.",
            "Review authentication, authorisation, input validation, API security, error handling, logging and configuration against OWASP Top 10 (2021) and ASVS.",
            "Write the assessment (per-category status: ok / findings / partial / manual), a machine-readable vulnerability report (id, severity, CWE, OWASP, file:line, evidence redacted) and prioritised remediation.",
            "State clearly what was NOT covered (DAST, pentest, threat modelling, infrastructure) – never claim the system is 'secure'.",
        ],
        "tools": [f"{TOOL} secrets <dir>", f"{TOOL} deps <dir>", f"{TOOL} review <dir>", "pip-audit / npm audit / osv-scanner"],
        "handoff": [("development", "Findings to fix before release.")],
        "quality": "Findings are evidenced; secrets are redacted in all output.",
    },
    "accessibility": {
        "procedure": [
            f"Run `{TOOL} a11y <html-or-dir> --tokens <design_system.json>` on templates/wireframes for built-in static checks.",
            f"If Playwright is available, run `{TOOL} a11y --axe <url>` against the running app (axe-core, WCAG 2.2 AA). If not available, say so.",
            "Review keyboard navigation, semantic HTML, ARIA usage, focus management, colour contrast, forms/errors and screen-reader considerations in the source.",
            "Produce the WCAG 2.2 AA compliance matrix with three explicit statuses: `fail` (automated), `pass-automated-partial`, and `manual-required`. **Never claim conformance** from automated checks alone.",
            "List the manual tests required (keyboard walkthrough, NVDA/JAWS/VoiceOver, 200% zoom/reflow, forced colours).",
        ],
        "tools": [f"{TOOL} a11y <file|dir> [--tokens f.json]", f"{TOOL} a11y --axe <url>"],
        "handoff": [("ui_ux", "Design-level defects."), ("development", "Code-level defects.")],
        "quality": "Automated vs manual findings are clearly separated.",
    },
    "devops": {
        "procedure": [
            "Read the quality gate results (test report, security, accessibility) and the project structure.",
            "Generate CI/CD pipeline (build, test, audit, secret scan, image build, gated production job), Dockerfile (non-root, healthcheck, pinned base), compose and deployment manifests (probes, resources, rolling update).",
            "Validate configuration where tooling exists (`docker build --check`, `kubectl --dry-run=client`, `yamllint`, `actionlint`); otherwise review by eye and say so.",
            "Recommend a deployment strategy (rolling/blue-green/canary) with rollback plan; write release notes citing real quality-gate numbers; write the deployment report/plan.",
            "**Never deploy.** Never run `kubectl apply`, `terraform apply`, `docker push`, `git push` to production branches, or any command that changes shared/production infrastructure. Present the exact commands for the human to run, or run them only after the `production_deploy` gate is approved AND the user repeats the confirmation for that specific command.",
        ],
        "tools": ["docker / kubectl --dry-run / yamllint / actionlint (when installed)"],
        "handoff": [("monitoring", "SLOs, health endpoints and dashboards to set up.")],
        "quality": "Pipeline has a manual approval step for production; no secrets in files; non-root containers.",
    },
    "monitoring": {
        "procedure": [
            "Obtain real telemetry: ask the user for log files / metrics export / incident notes (or a path). If none exist, say so plainly and produce an observability-setup plan instead – do not invent telemetry.",
            f"Analyse logs: `{TOOL} logs <file>` (levels, 5xx rate, latency p50/p95, repeated exceptions, anomalies) and summarise health and performance.",
            "Summarise incidents (impact, timeline, suspected cause, first response) and recommend improvements.",
            "Create improvement backlog items (id, title, type, priority, evidence). Append them to the PM's backlog as a new iteration proposal and message the Product Manager – this closes the continuous-improvement loop.",
        ],
        "tools": [f"{TOOL} logs <file>"],
        "handoff": [("product_manager", "Improvement backlog items with evidence.")],
        "quality": "Every claim cites a log line or metric.",
    },
}


# Optional MCP integrations (Jira / Confluence via the Atlassian MCP server, GitHub via the GitHub MCP server).
# READ operations are free; WRITE operations (create/update/comment/publish/PR) always need the user's explicit confirmation.
INTEGRATIONS: dict[str, list[str]] = {
    "performance_tester": ["**Jira (write, with confirmation):** create performance defects from failed targets in `performance_findings.json`.", "**GitHub (read):** read CI results and recent changes to the hot paths."],
    "privacy_compliance": ["**Jira (write, with confirmation):** create privacy findings for the team; put only locations and descriptions in tickets – never personal data values.", "**Confluence (read):** read existing privacy / data-classification policies the user references."],
    "codebase_analyst": ["**GitHub (read):** read open issues, recent PRs and branches for context on the area being changed.", "**Confluence (read):** read existing architecture or onboarding pages the user references."],
    "product_manager": ["**Confluence/Jira (read):** if the user points to a Confluence space/page or a Jira epic/project, read them as additional context for vision and PRD.",
                        "**Confluence (write, after `requirements` gate + user confirmation):** publish the PRD / vision as a Confluence page via `/pdlc-publish confluence`."],
    "business_analyst": ["**Jira (read):** read existing epics/stories to avoid duplicates and align ids.",
                         "**Jira (write, after `requirements` gate + user confirmation):** create epics (features) and stories with acceptance criteria from `user_stories.json` via `/pdlc-publish jira`; store the created issue keys in the RTM (`jira_key`)."],
    "solution_architect": ["**Confluence (read):** read existing architecture pages/standards the user references.", "**Confluence (write, after `design` gate + confirmation):** publish architecture + ADRs."],
    "technical_architect": ["**Confluence (write, after `design` gate + confirmation):** publish the technical specification and API documentation."],
    "ui_ux": ["**Confluence (read):** read existing design guidelines the user references."],
    "development": ["**GitHub (read):** read issues/PRs/branches for context.", "**GitHub (write, only when the user asks):** push the feature branch and open the pull request using `pull_request.md`. Never push to or merge into the default branch.",
                    "**Jira (read):** read the story being implemented; **(write, with confirmation)** transition it / add a comment with the PR link."],
    "code_review": ["**GitHub (write, with confirmation):** post the review as PR review comments (file/line, severity) on the open pull request."],
    "qa": ["**Jira (write, with confirmation):** create Bug issues from `defect_report.md` (steps, expected/actual, severity) linked to the story.", "**GitHub (read):** read CI results for the branch if available."],
    "security": ["**Jira (write, with confirmation):** create security issues for confirmed findings. Do NOT put secrets or exploit details in tickets – reference file:line only.", "**GitHub (read):** read Dependabot / code-scanning alerts if the connector exposes them."],
    "accessibility": ["**Jira (write, with confirmation):** create accessibility defects (WCAG criterion, element, remediation)."],
    "devops": ["**GitHub (write, with confirmation):** commit the generated workflow files to the feature branch; read Actions run status. Never trigger or approve a production deployment workflow.", "**Confluence (write, with confirmation):** publish release notes."],
    "monitoring": ["**Jira (write, with confirmation):** create improvement backlog items (type, priority, evidence) from `improvement_backlog.json`."],
}

MCP_RULES = """\
- MCP tools are **optional**. Before using one, check that it is actually available in this session (tool list). If it is not, skip the integration, say so, and continue with local files – never pretend a ticket/page/PR was created.
- **Read freely, write only with confirmation.** Before any create/update/transition/comment/publish/push/PR action show the user exactly what will be written (target project/space/repo, titles, count) and wait for an explicit "yes". Confirmation for one batch does not cover the next.
- Write nothing that was not approved at its gate (e.g. do not publish requirements to Jira before the `requirements` gate is approved).
- Never put secrets, personal data or internal financials in Jira/Confluence/GitHub content; do not paste client names or project codes beyond what the target item needs.
- Record every external write in `pdlc-docs/audit.md` (system, URL/key, time, what was written)."""
