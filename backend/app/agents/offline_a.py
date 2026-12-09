"""Simulated generators, part A: Product Manager, Business Analyst, Solution Architect, Technical Architect, UI/UX."""
from __future__ import annotations
import json
from datetime import date

from .offline_common import BANNER, FEATURES, Ctx, md_table


def product_manager(c: Ctx) -> dict[str, str]:
    feats = [{"id": i, "title": t, "description": d, "priority": p, "value": v, "effort": e, "score": round(v / e, 2)} for i, t, d, p, v, e in FEATURES]
    feats.sort(key=lambda f: -f["score"])
    kpis = md_table([["Cycle time reduction", "-40%", "Workflow timestamps"], ["Weekly active users", "70%", "Product analytics"], ["Availability", "99.9%", "Monitoring"],
                     ["p95 API latency", "< 300 ms", "APM"], ["CSAT", "≥ 4.3", "In-app survey"]], ["KPI", "Target", "Source"])
    vision = f"""{BANNER}# Product Vision – {c.name}

## Idea
{c.idea}

## Vision statement
Deliver **{c.name}** as the simplest, most trustworthy way for teams to achieve the outcome described above – measurably faster, with full traceability.

## Business objectives
1. Reduce cycle time of the core workflow by 40% within 2 quarters of launch.
2. Reach 70% weekly active usage among target users within 90 days.
3. Achieve ≥ 99.9% availability and CSAT ≥ 4.3/5.

## Stakeholders
{md_table([["Executive sponsor", "ROI, strategic alignment"], ["Product owner", "Scope, priorities, value"], ["End users", "Usability, speed"], ["Security & Compliance", "Access control, auditability, data protection"], ["Engineering / Operations", "Maintainability, observability"]], ["Stakeholder", "Interest"])}

## Target users
- **Contributor** – day-to-day work; needs speed and clarity.
- **Manager** – oversees progress; needs visibility and reporting.
- **Administrator** – configures access and policies.

## Scope
**In scope:** web app, REST API, role-based access, audit trail, reporting dashboard.
**Out of scope (v1):** native mobile apps, advanced AI features, multi-tenant billing.

## KPIs
{kpis}
{c.fb}{c.inbox_md}"""
    roadmap = f"""{BANNER}# Product Roadmap – {c.name}

{md_table([["Now (0–3 mo)", "MVP", "F1 Core workflow, F2 RBAC, F3 Audit trail", "Working MVP in pilot"],
           ["Next (3–6 mo)", "Insight & engagement", "F4 Dashboard, F5 Notifications", "Adoption ≥ 70% WAU"],
           ["Later (6–12 mo)", "Ecosystem", "F6 Integration API & webhooks, SSO, SLA reports", "≥ 3 integrations live"]], ["Horizon", "Theme", "Features", "Exit criteria"])}

## Risks & assumptions
- Assumes an SSO provider is available by month 3.
- Data-residency constraints may affect hosting region (consult Legal / Data Privacy Officer).
"""
    prd = f"""{BANNER}# Product Requirements Document – {c.name}

**Version:** 0.1 (draft)  **Date:** {date.today().isoformat()}  **Owner:** Product Manager Agent

## 1. Problem statement
{c.idea}

## 2. Goals & non-goals
Goals: see Vision objectives. Non-goals: native mobile, multi-tenant billing.

## 3. Personas
Contributor, Manager, Administrator.

## 4. Features (prioritised, MoSCoW; score = value/effort)
{md_table([[f["id"], f["title"], f["priority"], f["value"], f["effort"], f["score"]] for f in feats], ["ID", "Feature", "Priority", "Value", "Effort", "Score"])}

## 5. Non-functional requirements (summary)
Availability 99.9%, p95 < 300 ms, WCAG 2.2 AA, OWASP ASVS L2, audit logging of all state changes.

## 6. Success metrics
{kpis}

## 7. Dependencies & risks
Identity provider, hosting platform, data retention policy (Legal / DPO review required).

## 8. Release criteria
All Must features accepted; no open critical/high defects; security & accessibility sign-off.
{c.fb}{c.inbox_md}"""
    return {"product_vision": vision, "product_roadmap": roadmap, "prd": prd, "feature_backlog": json.dumps(feats, indent=2)}


def business_analyst(c: Ctx) -> dict[str, str]:
    feats = c.j("feature_backlog", [{"id": f[0], "title": f[1], "priority": f[3]} for f in FEATURES])
    ids = {f["id"] for f in feats}
    src = [
        ("US-1", "F1", "contributor", "create a new item with a title and description", "work is captured in one place", "Must",
         ["Given I am signed in, when I submit a title (3–120 chars), then an item is created in status 'draft'",
          "Given an empty title, when I submit, then I see a validation error and nothing is saved"]),
        ("US-2", "F1", "contributor", "move an item through its lifecycle (draft → active → done)", "progress is visible", "Must",
         ["Given a draft item, when I start it, then status becomes 'active'",
          "Given a done item, when I reopen it as a contributor, then the action is rejected"]),
        ("US-3", "F1", "manager", "search and filter items by status and owner", "I can find work quickly", "Should",
         ["Given 100 items, when I filter by status 'active', then only active items are listed in under 300 ms"]),
        ("US-4", "F2", "administrator", "assign roles to users", "access follows least privilege", "Must",
         ["Given an admin, when I assign role 'viewer', then the user can read but not modify items",
          "Given a non-admin, when I open role management, then access is denied (403)"]),
        ("US-5", "F3", "manager", "see who changed an item and when", "I can audit decisions", "Must",
         ["Given an item with changes, when I open its history, then each change shows actor, timestamp and old/new value"]),
        ("US-6", "F4", "manager", "view a dashboard of items by status", "I can track KPIs", "Should",
         ["Given items in several statuses, when I open the dashboard, then counts per status are shown and exportable as CSV"]),
        ("US-7", "F5", "contributor", "be notified when an item assigned to me changes", "I react quickly", "Should",
         ["Given an item assigned to me, when its status changes, then I receive an in-app notification within 1 minute"]),
        ("US-8", "F6", "administrator", "register a webhook for item events", "external systems stay in sync", "Could",
         ["Given a valid HTTPS URL, when an item is created, then the webhook receives a signed JSON payload",
          "Given an http:// URL, when I save, then it is rejected"]),
    ]
    stories = [{"id": i, "feature_id": f if f in ids else "F1", "as_a": a, "i_want": w, "so_that": s, "priority": p, "acceptance_criteria": ac}
               for i, f, a, w, s, p, ac in src]
    nfr = [("NFR-1", "Availability ≥ 99.9% monthly"), ("NFR-2", "p95 API latency < 300 ms at 200 RPS"), ("NFR-3", "WCAG 2.2 AA conformance"),
           ("NFR-4", "OWASP ASVS Level 2; secrets only from environment / secret manager"), ("NFR-5", "All state changes audit-logged, retained 12 months"),
           ("NFR-6", "Personal data handled per GDPR – Data Privacy Officer review required")]
    brd = f"""{BANNER}# Business Requirement Document – {c.name}

## Business context
{c.idea}

## Business requirements
{md_table([[f"BR-{i+1}", f["title"], f["priority"], f["id"]] for i, f in enumerate(feats)], ["ID", "Requirement", "Priority", "Feature"])}

## Business rules
- RULE-1: Only users with role ≥ contributor may create items.
- RULE-2: Completed items are immutable except by managers (reopen with reason).
- RULE-3: Every state change is recorded in the audit trail.

## Dependencies
Identity provider (OIDC), email gateway, hosting platform.
{c.fb}{c.inbox_md}"""
    frs = f"""{BANNER}# Functional Requirement Specification – {c.name}

## Functional requirements
{md_table([[f"FR-{n+1}", s["i_want"], s["feature_id"], s["priority"], s["id"]] for n, s in enumerate(stories)], ["ID", "Requirement", "Feature", "Priority", "Story"])}

## Non-functional requirements
{md_table([[a, b] for a, b in nfr], ["ID", "Requirement"])}

## Item lifecycle (business rule)
`draft → active → done`; `done → active` (manager only); `any → archived` (manager only).

## Dependencies
FR-4 (roles) precedes FR-1..FR-3; FR-5 (audit) depends on FR-1/FR-2; FR-7 depends on FR-2.
"""
    gh = [BANNER + "# Acceptance Criteria\n"]
    for s in stories:
        gh.append(f"## {s['id']} – {s['i_want']}\n```gherkin")
        for ac in s["acceptance_criteria"]:
            gh.append("Scenario: " + ac.split(", when")[0].replace("Given ", "")[:60])
            gh.append("  " + ac.replace(", when", "\n  When").replace(", then", "\n  Then"))
        gh.append("```\n")
    gaps = f"""{BANNER}# Requirement Gaps & Open Questions

{md_table([["GAP-1", "Authentication provider not specified (OIDC vs SAML).", "High", "Architect / Security"],
           ["GAP-2", "Data retention and deletion policy undefined.", "High", "Legal / DPO"],
           ["GAP-3", "Expected concurrent users and data volume unknown (sizing).", "Medium", "Product Owner"],
           ["GAP-4", "Notification channels beyond in-app/email not defined.", "Low", "Product Owner"],
           ["GAP-5", "Export formats other than CSV?", "Low", "Business"]], ["ID", "Gap / question", "Impact", "Owner"])}
"""
    rtm = [{"requirement_id": f"FR-{n+1}", "feature_id": s["feature_id"], "story_ids": [s["id"]], "test_case_ids": [], "status": "specified"} for n, s in enumerate(stories)]
    return {"brd": brd, "frs": frs, "user_stories": json.dumps(stories, indent=2), "acceptance_criteria": "\n".join(gh),
            "requirement_gaps": gaps, "rtm": json.dumps(rtm, indent=2)}


def solution_architect(c: Ctx) -> dict[str, str]:
    diagram = """flowchart LR
  subgraph Client
    SPA[Angular SPA]
  end
  subgraph Edge
    GW[API Gateway / WAF]
  end
  subgraph Platform
    API[FastAPI Service]
    WK[Background Worker]
    CACHE[(Redis Cache)]
    DB[(PostgreSQL)]
    MQ[[Message Queue]]
  end
  IDP[OIDC Identity Provider]
  MAIL[Email Gateway]
  OBS[Observability Stack]
  SPA --> GW --> API
  API --> DB
  API --> CACHE
  API --> MQ --> WK
  WK --> MAIL
  API -. OIDC .-> IDP
  API -. metrics and logs .-> OBS"""
    sad = f"""{BANNER}# Solution Architecture Document – {c.name}

## 1. Architecture goals
Modular, secure-by-default, horizontally scalable, observable, cost-aware.

## 2. Architecture style
**Modular monolith** (single deployable, strict module boundaries) plus an async worker – chosen over microservices because team size and domain complexity do not yet justify distributed-system overhead (ADR-001).

## 3. Components
{md_table([["Angular SPA", "UI, state, accessibility"], ["API Gateway/WAF", "TLS, rate limiting, OWASP rules"], ["FastAPI service", "REST API, domain logic, authorization"], ["Worker", "Notifications, webhooks, exports"], ["PostgreSQL", "System of record"], ["Redis", "Cache, rate-limit counters"], ["Message queue", "Async decoupling"], ["OIDC IdP", "Authentication / SSO"]], ["Component", "Responsibility"])}

## 4. Integration architecture
REST/JSON over HTTPS; OIDC for identity; signed outbound webhooks; email via SMTP/API. Contracts versioned under `/api/v1`.

## 5. Scalability strategy
Stateless API pods behind a load balancer (HPA on CPU/RPS), read-through cache, connection pooling, queue-based back-pressure, DB read replicas when needed.

## 6. Availability strategy
Multi-AZ, rolling updates with readiness probes, DB automated failover, RPO ≤ 15 min / RTO ≤ 1 h.

## 7. Security architecture
OIDC + short-lived JWT, RBAC in service layer, Pydantic input validation, secrets in a secret manager, TLS everywhere, audit log.

## 8. Architectural risks
{md_table([["R1", "Single DB is a SPOF/bottleneck", "Managed HA Postgres + replicas"], ["R2", "IdP outage blocks login", "Token caching, break-glass admin"], ["R3", "Scope growth erodes module boundaries", "Architecture fitness tests in CI"]], ["ID", "Risk", "Mitigation"])}
{c.fb}{c.inbox_md}"""
    hld = f"""{BANNER}# High-Level Design – {c.name}

## Logical view
Modules: `identity`, `items` (core domain), `audit`, `reporting`, `notifications`, `integrations`. Modules interact via service interfaces; no cross-module DB access.

## Data view
Entities: User, Role, Item, AuditEvent, Notification, Webhook. PostgreSQL with migrations; soft-delete for items.

## Deployment view
Containers on Kubernetes: `api` (≥2 replicas), `worker` (≥1), managed Postgres, managed Redis.

## Cross-cutting
JSON logging with correlation id, RED metrics, OpenTelemetry tracing, environment-based configuration.
"""
    tech = [
        {"area": "Frontend", "choice": "Angular + TypeScript", "alternatives": ["React", "Vue"], "rationale": "Mandated stack; strong typing, enterprise tooling."},
        {"area": "Backend", "choice": "Python 3.12 + FastAPI + Pydantic", "alternatives": ["Django REST", "NestJS"], "rationale": "Mandated stack; async, OpenAPI-first, validation."},
        {"area": "Database", "choice": "PostgreSQL 16", "alternatives": ["MySQL", "SQL Server"], "rationale": "ACID, JSONB, mature HA."},
        {"area": "Cache/Queue", "choice": "Redis", "alternatives": ["RabbitMQ", "Azure Service Bus"], "rationale": "One component for cache, rate limits, light queueing."},
        {"area": "Identity", "choice": "OIDC (enterprise IdP)", "alternatives": ["SAML", "Local accounts"], "rationale": "SSO, MFA, centralised lifecycle."},
        {"area": "Observability", "choice": "OpenTelemetry + Prometheus/Grafana", "alternatives": ["Datadog"], "rationale": "Vendor-neutral."},
    ]
    adrs = f"""{BANNER}# Architecture Decision Records

## ADR-001: Modular monolith over microservices
- **Status:** Proposed. **Context:** small team, evolving domain. **Decision:** one deployable with enforced module boundaries.
- **Consequences:** simpler ops/testing; coarse scaling; extraction path preserved via module interfaces.

## ADR-002: PostgreSQL as system of record
- **Status:** Proposed. **Decision:** managed PostgreSQL with migrations. **Consequences:** transactional integrity; HA planning needed.

## ADR-003: OIDC for authentication, RBAC in service layer
- **Status:** Proposed. **Decision:** delegate authN to the IdP; authorise per action in services. **Consequences:** SSO/MFA; IdP dependency.

## ADR-004: API-first with OpenAPI
- **Status:** Proposed. **Decision:** contract before implementation. **Consequences:** parallel frontend/backend work.
"""
    return {"solution_architecture": sad, "hld": hld, "architecture_diagram": diagram,
            "tech_recommendations": json.dumps(tech, indent=2), "adrs": adrs}


def technical_architect(c: Ctx) -> dict[str, str]:
    api = f"""openapi: 3.0.3
info:
  title: {c.name} API
  version: 1.0.0
servers:
  - url: /api/v1
security:
  - bearerAuth: []
paths:
  /items:
    get:
      summary: List items
      parameters:
        - name: status
          in: query
          schema: {{$ref: '#/components/schemas/ItemStatus'}}
        - name: limit
          in: query
          schema: {{type: integer, minimum: 1, maximum: 200, default: 50}}
      responses:
        '200': {{description: OK}}
    post:
      summary: Create item
      requestBody:
        required: true
        content:
          application/json:
            schema: {{$ref: '#/components/schemas/ItemCreate'}}
      responses:
        '201': {{description: Created}}
        '422': {{description: Validation error}}
  /items/{{id}}:
    get:
      summary: Get item
      parameters:
        - {{name: id, in: path, required: true, schema: {{type: string}}}}
      responses:
        '200': {{description: OK}}
        '404': {{description: Not found}}
  /items/{{id}}/transition:
    post:
      summary: Move item to a new status
      parameters:
        - {{name: id, in: path, required: true, schema: {{type: string}}}}
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [to]
              properties:
                to: {{$ref: '#/components/schemas/ItemStatus'}}
      responses:
        '200': {{description: OK}}
        '403': {{description: Forbidden}}
        '409': {{description: Invalid transition}}
  /items/{{id}}/history:
    get:
      summary: Audit history of an item
      parameters:
        - {{name: id, in: path, required: true, schema: {{type: string}}}}
      responses:
        '200': {{description: OK}}
components:
  securitySchemes:
    bearerAuth: {{type: http, scheme: bearer, bearerFormat: JWT}}
  schemas:
    ItemStatus: {{type: string, enum: [draft, active, done, archived]}}
    ItemCreate:
      type: object
      required: [title]
      properties:
        title: {{type: string, minLength: 3, maxLength: 120}}
        description: {{type: string, maxLength: 4000}}
"""
    ddl = """CREATE TABLE users (
  id UUID PRIMARY KEY, email TEXT NOT NULL UNIQUE, display_name TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('admin','manager','contributor','viewer')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE items (
  id UUID PRIMARY KEY, title VARCHAR(120) NOT NULL CHECK (char_length(title) >= 3),
  description TEXT, status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','active','done','archived')),
  owner_id UUID REFERENCES users(id), deleted_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE INDEX ix_items_status ON items(status) WHERE deleted_at IS NULL;
CREATE INDEX ix_items_owner ON items(owner_id);
CREATE TABLE audit_events (
  id BIGSERIAL PRIMARY KEY, item_id UUID NOT NULL REFERENCES items(id), actor TEXT NOT NULL,
  action TEXT NOT NULL, old_value JSONB, new_value JSONB, at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE INDEX ix_audit_item ON audit_events(item_id, at);
CREATE TABLE webhooks (
  id UUID PRIMARY KEY, url TEXT NOT NULL CHECK (url LIKE 'https://%'), secret_ref TEXT NOT NULL, active BOOLEAN NOT NULL DEFAULT true);"""
    seq = """sequenceDiagram
  autonumber
  actor U as Contributor
  participant SPA as Angular SPA
  participant API as FastAPI
  participant AUTH as AuthZ
  participant SVC as Item Service
  participant DB as PostgreSQL
  U->>SPA: Submit new item
  SPA->>API: POST /api/v1/items (JWT)
  API->>AUTH: authorize(user, items:create)
  AUTH-->>API: allowed
  API->>SVC: create(ItemCreate)
  SVC->>DB: INSERT item (status=draft)
  SVC->>DB: INSERT audit_event
  SVC-->>API: Item
  API-->>SPA: 201 Created
  SPA-->>U: Show confirmation"""
    lld = f"""{BANNER}# Low-Level Design – {c.name}

## Module layout (backend)
```
app/
  models.py       # domain dataclasses + validation
  repository.py   # persistence port + in-memory adapter (Postgres adapter in infra)
  service.py      # business rules (lifecycle, audit)
  main.py         # FastAPI routes, schemas, error handlers
```

## Domain rules
- Title 3–120 chars. Transitions: draft→active, active→done, done→active (manager), any→archived (manager).
- Each mutation appends an audit event (actor, action, old/new).

## Error handling
ValidationError→422, NotFound→404, InvalidTransition→409, Forbidden→403. Body: `{{"error": {{"code", "message"}}}}`. No stack traces to clients.

## Concurrency
Optimistic locking via `updated_at`; repository operations are thread-safe.
{c.fb}{c.inbox_md}"""
    spec = f"""{BANNER}# Technical Specification

## Service boundaries & contracts
`items` owns Item data; other modules consume it through `ItemService` only. Events: `item.created`, `item.transitioned`.

## Coding standards
- Python: PEP 8, type hints, docstrings on public API, functions ≤ 60 lines, complexity ≤ 10, no bare `except`, no secrets in code.
- TypeScript: strict mode, no `any`, OnPush change detection, accessibility lint rules.
- Tests: unit tests for every business rule; ≥ 80% coverage target.

## Error handling & logging
Structured JSON logs with correlation id; exponential-backoff retries for outbound calls; idempotency keys on webhook delivery.

## Security requirements
Parameterised SQL only; validate all input via Pydantic; authorise every route; rate limit per user.
"""
    return {"lld": lld, "api_spec": api, "db_schema": ddl, "sequence_diagrams": seq, "tech_spec": spec}


def ui_ux(c: Ctx) -> dict[str, str]:
    journey = f"""journey
  title {c.name[:40]} - Contributor journey
  section Sign in
    Open application: 4: Contributor
    Sign in with SSO: 3: Contributor
  section Create work
    Open new item form: 5: Contributor
    Enter title and description: 4: Contributor
    Submit and see confirmation: 5: Contributor
  section Track progress
    View item list and filter: 4: Contributor, Manager
    Move item to Active: 5: Contributor
    Review dashboard: 4: Manager"""
    safe = c.name.replace("<", "").replace(">", "").replace("&", "and")
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{safe} - Items (wireframe)</title>
<style>
 body{{font-family:system-ui,sans-serif;margin:0;color:#1a1a1a;background:#fff}}
 .skip{{position:absolute;left:-999px}} .skip:focus{{left:8px;top:8px;background:#fff;padding:8px}}
 header,nav,main,footer{{padding:12px 24px}} header{{background:#0b3d91;color:#fff}} nav a{{margin-right:16px;color:#0b3d91}}
 table{{border-collapse:collapse;width:100%}} th,td{{border:1px solid #767676;padding:8px;text-align:left}}
 label{{display:block;margin-top:12px;font-weight:600}} input,select,textarea,button{{font:inherit;padding:8px;min-height:44px}}
 :focus-visible{{outline:3px solid #ffb000;outline-offset:2px}}
</style>
</head>
<body>
<a class="skip" href="#main">Skip to main content</a>
<header><h1>{safe}</h1></header>
<nav aria-label="Primary"><a href="#items">Items</a><a href="#dashboard">Dashboard</a><a href="#admin">Administration</a></nav>
<main id="main">
 <section aria-labelledby="new-h"><h2 id="new-h">Create item</h2>
  <form action="#" method="post" novalidate>
   <label for="title">Title <span aria-hidden="true">*</span></label>
   <input id="title" name="title" required aria-required="true" aria-describedby="title-help" autocomplete="off">
   <small id="title-help">3-120 characters.</small>
   <label for="desc">Description</label><textarea id="desc" name="desc" rows="3"></textarea>
   <label for="owner">Owner</label><select id="owner" name="owner"><option>Me</option><option>Team</option></select>
   <p><button type="submit">Create item</button></p>
   <div role="status" aria-live="polite" id="form-status"></div>
  </form></section>
 <section aria-labelledby="list-h" id="items"><h2 id="list-h">Items</h2>
  <label for="f-status">Filter by status</label><select id="f-status"><option>All</option><option>Draft</option><option>Active</option><option>Done</option></select>
  <table><caption>List of items</caption><thead><tr><th scope="col">Title</th><th scope="col">Status</th><th scope="col">Owner</th><th scope="col">Actions</th></tr></thead>
  <tbody><tr><td>Sample item</td><td>Draft</td><td>Me</td><td><button type="button">Start</button></td></tr></tbody></table></section>
</main>
<footer><p>Help: support@example.com</p></footer>
</body></html>"""
    ds = {"colors": {"primary": "#0b3d91", "onPrimary": "#ffffff", "background": "#ffffff", "surface": "#f4f6fa", "text": "#1a1a1a", "textMuted": "#4a4a4a",
                     "onSurface": "#1a1a1a", "success": "#146c2e", "danger": "#b00020", "focus": "#ffb000"},
          "typography": {"fontFamily": "system-ui, 'Segoe UI', sans-serif", "base": "16px", "scale": [12, 14, 16, 20, 24, 32]},
          "spacing": [4, 8, 12, 16, 24, 32], "radius": {"sm": 4, "md": 8}, "breakpoints": {"sm": 576, "md": 768, "lg": 1200}, "minTargetSize": "44px",
          "components": ["AppShell", "Button", "TextField", "Select", "DataTable", "StatusBadge", "Toast(role=status)", "Dialog(focus trap)", "Pagination"]}
    spec = f"""{BANNER}# UI Specification – {c.name}

## Personas
{md_table([["Contributor", "Creates/updates items daily", "Speed, clarity"], ["Manager", "Oversees progress", "Visibility, reports"], ["Administrator", "Manages access", "Control, safety"]], ["Persona", "Context", "Needs"])}

## Navigation structure
Items · Dashboard · Administration (admin only). Primary nav as `<nav aria-label="Primary">`; breadcrumbs on detail pages.

## Key screens
Item list (filter/sort/paginate), Create/Edit item, Item detail + history, Dashboard, Role management.

## Recommended components
Angular CDK (a11y, overlay), a themed component library using the design tokens, a charting library with a data-table alternative.

## Responsive behaviour
Mobile-first; table → card list under 576px; nav collapses to a menu button; content reflows at 320px without horizontal scrolling.
{c.fb}{c.inbox_md}"""
    chk = f"""{BANNER}# Accessibility Checklist (design time)

- [ ] Contrast ≥ 4.5:1 text, ≥ 3:1 UI components (tokens validated automatically)
- [ ] All functionality via keyboard; visible focus indicator
- [ ] Target size ≥ 24×24 CSS px (design uses 44px) – WCAG 2.2 SC 2.5.8
- [ ] Labels for every field; errors identified in text and linked via aria-describedby
- [ ] Landmarks, one `h1`, logical heading order, skip link
- [ ] Status messages announced via `role=status`
- [ ] Dialogs trap and restore focus; drag actions have a non-drag alternative (SC 2.5.7)
- [ ] Authentication without cognitive tests (SC 3.3.8)
"""
    return {"user_journey": journey, "wireframes": html, "ui_spec": spec, "design_system": json.dumps(ds, indent=2), "ux_accessibility_checklist": chk}
