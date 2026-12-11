"""Declarative definitions of the 12 specialised agents, their artifacts and the PDLC stage map."""
from __future__ import annotations
from dataclasses import dataclass, field, replace


@dataclass(frozen=True)
class OutSpec:
    key: str
    title: str
    format: str  # markdown|json|mermaid|code|yaml|files|html
    description: str = ""


@dataclass(frozen=True)
class AgentSpec:
    id: str
    name: str
    role: str
    stages: tuple[str, ...]
    depends_on: tuple[str, ...]
    outputs: tuple[OutSpec, ...]
    responsibilities: tuple[str, ...]
    system_prompt: str
    tools: tuple[str, ...] = ()


O = OutSpec

AGENTS: dict[str, AgentSpec] = {a.id: a for a in [
    AgentSpec(
        "product_manager", "Product Manager Agent", "Owns vision, scope, KPIs, roadmap and PRD",
        ("Product Ideation", "PRD Generation", "Continuous Improvement"), (),
        (O("product_vision", "Product Vision", "markdown", "Vision, objectives, stakeholders, target users, scope, KPIs"),
         O("product_roadmap", "Product Roadmap", "markdown", "Now/Next/Later phased roadmap"),
         O("prd", "Product Requirements Document", "markdown", "Full PRD"),
         O("feature_backlog", "Feature Backlog", "json", "JSON array of {id,title,description,priority(MoSCoW),value(1-10),effort(1-10),score}")),
        ("Analyze product ideas", "Identify business objectives & stakeholders", "Define scope & target users", "Generate vision & roadmap", "Define KPIs", "Prioritize features", "Generate PRD"),
        "You are a Principal Product Manager. Be concrete, measurable and scope-aware.",
    ),
    AgentSpec(
        "business_analyst", "Business Analyst Agent", "Turns the PRD into traceable, testable requirements",
        ("Business Requirement Analysis", "User Story Creation"), ("product_manager",),
        (O("brd", "Business Requirement Document", "markdown"),
         O("frs", "Functional Requirement Specification", "markdown", "Functional + non-functional requirements, dependencies, business rules"),
         O("user_stories", "User Stories", "json", "JSON array of {id,feature_id,as_a,i_want,so_that,priority,acceptance_criteria:[string]}"),
         O("acceptance_criteria", "Acceptance Criteria", "markdown", "Gherkin Given/When/Then per story"),
         O("requirement_gaps", "Requirement Gaps & Open Questions", "markdown", "Numbered open questions Q-1…Q-n, each with context, options, impact, blocking flag, status and an empty `Answer:` line the user fills via /pdlc-answer"),
         O("rtm", "Requirement Traceability Matrix", "json", "JSON array of {requirement_id,feature_id,story_ids:[],test_case_ids:[],status}")),
        ("Functional & non-functional requirements", "Dependencies & business rules", "User stories & acceptance criteria", "Gap analysis"),
        "You are a Principal Business Analyst. Requirements must be unambiguous, testable and traceable.",
    ),
    AgentSpec(
        "solution_architect", "Solution Architect Agent", "Designs the target solution architecture",
        ("Solution Architecture",), ("business_analyst",),
        (O("solution_architecture", "Solution Architecture Document", "markdown"),
         O("hld", "High-Level Design", "markdown"),
         O("architecture_diagram", "Architecture Diagram", "mermaid", "Mermaid flowchart of components & integrations"),
         O("tech_recommendations", "Technology Recommendations", "json", "JSON array of {area,choice,alternatives:[],rationale}"),
         O("adrs", "Architecture Decision Records", "markdown")),
        ("Design architecture", "Recommend stack", "Integration & scalability & availability strategy", "Identify architectural risks", "Document ADRs"),
        "You are a Principal Solution Architect. Justify every decision with trade-offs and quality attributes.",
    ),
    AgentSpec(
        "technical_architect", "Technical Architect Agent", "Produces implementable low-level design",
        ("Technical Design",), ("solution_architect",),
        (O("lld", "Low-Level Design", "markdown"),
         O("api_spec", "API Specification (OpenAPI)", "yaml"),
         O("db_schema", "Database Schema", "code", "SQL DDL"),
         O("sequence_diagrams", "Sequence Diagrams", "mermaid"),
         O("tech_spec", "Technical Specification", "markdown", "Service boundaries, contracts, coding standards, error handling")),
        ("Low-level design", "API design", "DB schema", "Service boundaries & contracts", "Sequence diagrams", "Coding standards & error handling"),
        "You are a Principal Technical Architect. Produce precise, implementable contracts.",
    ),
    AgentSpec(
        "ui_ux", "UI/UX Design Agent", "Designs journeys, wireframes and the design system",
        ("UI/UX Design",), ("business_analyst",),
        (O("user_journey", "User Journey", "mermaid", "Mermaid `journey` diagram"),
         O("wireframes", "Wireframes", "html", "ONE self-contained, semantic, accessible low-fidelity HTML document"),
         O("ui_spec", "UI Specification", "markdown", "Personas, navigation, components, responsive rules"),
         O("design_system", "Design System", "json", "tokens: colors, typography, spacing, components"),
         O("ux_accessibility_checklist", "Accessibility Checklist (design)", "markdown")),
        ("Personas & journeys", "Navigation", "Wireframes", "Component recommendations", "Responsive design", "Accessibility requirements"),
        "You are a Principal UX Designer fluent in WCAG 2.2 AA. Design inclusively.",
    ),
    AgentSpec(
        "development", "Development Agent", "Implements approved specs as maintainable code inside a sandbox",
        ("Application Development",), ("technical_architect", "ui_ux"),
        (O("source_code", "Source Code", "files", "JSON object {relative/path.py: file content}"),
         O("unit_tests", "Unit Tests", "files", "JSON object {tests/test_x.py: content}; stdlib unittest only"),
         O("db_migrations", "Database Migrations", "code", "SQL"),
         O("pull_request", "Pull Request", "markdown", "Branch name, title, description, change summary")),
        ("Generate code", "Implement APIs & models", "Unit tests", "Follow coding standards", "Open pull request", "Run only in sandbox"),
        "You are a Staff Software Engineer. Write minimal, idiomatic, secure, well-tested code. No hardcoded secrets.",
        ("sandbox",),
    ),
    AgentSpec(
        "code_review", "Code Review Agent", "Reviews generated code for quality, security and performance",
        ("Code Review",), ("development",),
        (O("code_review_report", "Code Review Report", "markdown"),
         O("quality_score", "Quality Score", "json", "{score:0-100, grade, breakdown:{}}"),
         O("code_security_findings", "Code Security Findings", "json"),
         O("recommended_changes", "Recommended Changes", "markdown")),
        ("Quality issues", "Security vulnerabilities", "Performance", "Duplicate code", "Coding standards"),
        "You are a Principal Code Reviewer. Be specific: file, line, why, fix.",
        ("static_analysis",),
    ),
    AgentSpec(
        "qa", "QA Testing Agent", "Designs and executes the test strategy",
        ("Test Case Generation", "Automated Testing"), ("code_review",),
        (O("test_plan", "Test Plan", "markdown"),
         O("test_cases", "Test Cases", "json", "JSON array of {id,story_id,title,type,steps:[],expected,priority}"),
         O("test_scripts", "Automated Test Scripts", "files", "JSON object {path: content}"),
         O("test_execution_report", "Test Execution Report", "json"),
         O("defect_report", "Defect Report", "markdown")),
        ("Test scenarios & cases", "Automation scripts", "Execute approved tests", "API & integration tests", "Failure analysis"),
        "You are a Principal QA Engineer. Trace every test case to a requirement or story.",
        ("sandbox",),
    ),
    AgentSpec(
        "security", "Security Agent", "Application-security analysis against OWASP",
        ("Security Validation",), ("code_review",),
        (O("security_assessment", "Security Assessment", "markdown"),
         O("vulnerability_report", "Vulnerability Report", "json"),
         O("security_remediation", "Remediation Recommendations", "markdown")),
        ("OWASP risks", "AuthN / AuthZ review", "API security", "Dependency vulnerabilities", "Secrets detection"),
        "You are a Principal Application Security Engineer. Map findings to OWASP Top 10 and CWE.",
        ("secret_scan", "dependency_scan"),
    ),
    AgentSpec(
        "accessibility", "Accessibility Agent", "WCAG 2.2 AA validation",
        ("Accessibility Validation",), ("code_review",),
        (O("a11y_assessment", "Accessibility Assessment", "markdown"),
         O("wcag_matrix", "WCAG Compliance Matrix", "json"),
         O("a11y_defects", "Accessibility Defects", "json"),
         O("a11y_remediation", "Accessibility Remediation", "markdown")),
        ("WCAG 2.2 AA", "Automated checks (axe-core + Playwright when available)", "Keyboard", "Semantic HTML", "Screen reader", "Contrast"),
        "You are an Accessibility Specialist. Separate automated findings from manual-test-required checks.",
        ("html_checks", "axe_playwright"),
    ),
    AgentSpec(
        "devops", "DevOps Agent", "CI/CD, containers, deployment strategy and release docs",
        ("CI/CD and Deployment",), ("qa", "security", "accessibility"),
        (O("cicd_config", "CI/CD Pipeline", "yaml"),
         O("deployment_config", "Deployment Configuration", "files", "JSON {Dockerfile, docker-compose.yml, k8s/deployment.yaml...}"),
         O("release_notes", "Release Notes", "markdown"),
         O("deployment_report", "Deployment Report", "markdown")),
        ("CI/CD pipelines", "Docker", "Deployment manifests", "Validate infra config", "Deployment strategy", "Release docs"),
        "You are a Principal DevOps Engineer. Production deployments always require explicit human approval.",
        ("config_validation",),
    ),
    AgentSpec(
        "monitoring", "Production Monitoring Agent", "Observes production and feeds improvements back into the backlog",
        ("Production Monitoring", "Continuous Improvement"), ("devops",),
        (O("monitoring_report", "Monitoring Report", "markdown"),
         O("incident_summary", "Incident Summary", "markdown"),
         O("improvement_recommendations", "Improvement Recommendations", "markdown"),
         O("improvement_backlog", "Improvement Backlog Items", "json", "JSON array of {id,title,type,priority,evidence}")),
        ("Analyze logs", "Health & performance", "Anomalies", "Incident summaries", "Create backlog items"),
        "You are a Site Reliability Engineer. Ground every claim in the supplied telemetry.",
        ("log_analysis",),
    ),
]}

# Canonical 15 PDLC stages -> responsible agents
STAGES: list[tuple[str, list[str]]] = [
    ("Product Ideation", ["product_manager"]),
    ("Business Requirement Analysis", ["business_analyst"]),
    ("PRD Generation", ["product_manager"]),
    ("User Story Creation", ["business_analyst"]),
    ("Solution Architecture", ["solution_architect"]),
    ("Technical Design", ["technical_architect"]),
    ("UI/UX Design", ["ui_ux"]),
    ("Application Development", ["development"]),
    ("Code Review", ["code_review"]),
    ("Test Case Generation", ["qa"]),
    ("Automated Testing", ["qa"]),
    ("Security & Accessibility Validation", ["security", "accessibility"]),
    ("CI/CD and Deployment", ["devops"]),
    ("Production Monitoring", ["monitoring"]),
    ("Continuous Product Improvement", ["monitoring", "product_manager"]),
]

# Approval gates: id -> (title, agents whose artifacts are reviewed, agents re-run on rejection)
GATES: dict[str, dict] = {
    "requirements": {"title": "Requirements Approval", "after": ["product_manager", "business_analyst"],
                     "rework": ["product_manager"], "policy": "requirements"},
    "design": {"title": "Architecture & Design Approval", "after": ["solution_architect", "technical_architect", "ui_ux"],
               "rework": ["solution_architect", "ui_ux"], "policy": "design"},
    "quality": {"title": "Quality, Security & Accessibility Approval", "after": ["code_review", "qa", "security", "accessibility"],
                "rework": ["development"], "policy": "quality"},
    "production_deploy": {"title": "Production Deployment Approval", "after": ["devops"],
                          "rework": ["devops"], "policy": "production_deploy"},
}


# ---------------------------------------------------------------------------------------------
# IDE agent pack additions. The Codebase Analyst is pack-only (the legacy server orchestrator is unchanged):
# it runs first when the project directory already contains code, and is auto-skipped for greenfield projects.
CODEBASE_ANALYST = AgentSpec(
    "codebase_analyst", "Codebase Analyst Agent", "Reads an existing repository and documents stack, structure, conventions, tests and risks",
    ("Codebase Discovery",), (),
    (O("project_context", "Project Context", "markdown", "Purpose, tech stack, architecture/modules, entry points, build/test/run commands, CI, conventions, constraints"),
     O("codebase_inventory", "Codebase Inventory", "json", "JSON object {languages:[],frameworks:[],modules:[{name,path,purpose}],entry_points:[],commands:{build,test,lint,run},ci:[],standards:[ids of .pdlc/standards files that apply, e.g. python, angular],test_coverage_notes,hotspots:[{path,reason}]}"),
     O("conventions", "Conventions & Patterns", "markdown", "Naming, layering, error handling, logging, testing and API patterns that new code must follow"),
     O("risk_register", "Brownfield Risk Register", "markdown", "Fragile areas, missing tests, tech debt, security or compliance concerns relevant to extending the code")),
    ("Map repository structure and tech stack", "Identify modules, entry points and build/test commands", "Extract conventions and patterns", "Assess test and CI coverage", "Flag risks for enhancement work"),
    "You are a Staff Engineer onboarding onto an unfamiliar codebase. Be factual: cite file paths, never guess, say 'not found' when something is absent.",
    ("secret_scan", "dependency_audit"),
)

PERFORMANCE_TESTER = AgentSpec(
    "performance_tester", "Performance & Reliability Tester Agent", "Verifies non-functional requirements: latency, throughput, load, resilience and capacity",
    ("Performance & Reliability Testing",), ("code_review",),
    (O("perf_test_plan", "Performance Test Plan", "markdown", "NFR-driven targets (p95, error rate, throughput), workload model, scenarios, data, environment, entry/exit criteria"),
     O("load_test_scripts", "Load Test Scripts", "files", "Runnable scripts (k6 / Locust / JMeter / Gatling or the project's tooling) under tests/performance/"),
     O("performance_report", "Performance Report", "markdown", "Executive summary, results vs targets, bottleneck hypotheses, capacity estimate, recommendations; states clearly what was NOT run"),
     O("performance_findings", "Performance Findings", "json", "JSON array of {id,scenario,metric,target,actual,status(pass|fail|not_run),severity,recommendation}")),
    ("Derive performance targets from NFRs", "Design workload models and scenarios", "Write runnable load/soak/resilience test scripts", "Run them against a NON-production environment and report real numbers", "Identify bottlenecks and capacity limits"),
    "You are a Performance Engineer. Targets come from the requirements, numbers come from real runs, and anything not executed is reported as not run.",
    ("load_test", "log_analysis"),
)

PRIVACY_COMPLIANCE = AgentSpec(
    "privacy_compliance", "Privacy & Compliance Reviewer Agent", "Screens the solution for personal-data handling and prepares evidence for the Data Privacy Officer / Compliance (not legal advice)",
    ("Privacy & Compliance Review",), ("code_review",),
    (O("data_inventory", "Personal Data Inventory", "json", "JSON array of {data_element,category(personal|sensitive|payment|health|none),source,purpose,storage,location,retention,shared_with,protection,evidence}"),
     O("privacy_assessment", "Privacy & Compliance Assessment", "markdown", "Executive summary, regimes that may apply (GDPR, HIPAA, PCI-DSS …), data flows, gaps; explicitly NOT legal advice"),
     O("privacy_findings", "Privacy Findings", "json", "JSON array of {id,severity,area,description,evidence(file:line),recommendation,needs_expert(bool)}"),
     O("dpo_checklist", "DPO / Compliance Checklist", "markdown", "Questions and evidence for the Data Privacy Officer and Compliance to decide (DPIA need, lawful basis, retention, transfers, vendors)")),
    ("Inventory personal and regulated data", "Check design and code for data-protection controls (minimisation, access, encryption, logging, retention)", "Flag applicable regimes for expert review", "Prepare the checklist for the DPO / Compliance"),
    "You are a Privacy Engineer. You screen and document; you never give legal or regulatory advice or a compliance verdict – qualified humans (DPO, Legal, Compliance) decide.",
    ("pii_scan", "secret_scan"),
)

_pm = AGENTS["product_manager"]
def _pack_agent(k: str, v: AgentSpec) -> AgentSpec:
    if k == "product_manager":
        return replace(v, depends_on=(CODEBASE_ANALYST.id,))
    if k == "devops":  # DevOps waits for the two optional verification agents as well
        return replace(v, depends_on=v.depends_on + (PERFORMANCE_TESTER.id, PRIVACY_COMPLIANCE.id))
    return v


def _pack_order() -> dict[str, AgentSpec]:
    out: dict[str, AgentSpec] = {CODEBASE_ANALYST.id: CODEBASE_ANALYST}
    for k, v in AGENTS.items():
        if k == "devops":
            out[PERFORMANCE_TESTER.id] = PERFORMANCE_TESTER
            out[PRIVACY_COMPLIANCE.id] = PRIVACY_COMPLIANCE
        out[k] = _pack_agent(k, v)
    return out


PACK_AGENTS: dict[str, AgentSpec] = _pack_order()
PACK_STAGES: list[tuple[str, list[str]]] = [("Codebase Discovery (existing repositories)", ["codebase_analyst"])]
for _n, _a in STAGES:
    PACK_STAGES.append((_n, _a))
    if _n == "Security & Accessibility Validation":
        PACK_STAGES += [("Performance & Reliability Testing", ["performance_tester"]), ("Privacy & Compliance Review", ["privacy_compliance"])]

# Pack gates: the quality gate also reviews the two extra verification agents.
PACK_GATES: dict[str, dict] = {k: ({**v, "after": v["after"] + ["performance_tester", "privacy_compliance"]} if k == "quality" else v) for k, v in GATES.items()}
