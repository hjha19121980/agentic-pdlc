from __future__ import annotations
from enum import Enum
from typing import Any, Literal
from pydantic import BaseModel, Field


class RunStatus(str, Enum):
    pending = "pending"
    running = "running"
    awaiting_approval = "awaiting_approval"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"


class AgentStatus(str, Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"
    skipped = "skipped"
    needs_rework = "needs_rework"


class ApprovalDecision(str, Enum):
    approve = "approve"
    reject = "reject"
    modify = "modify"


class ApprovalPolicy(BaseModel):
    """Configurable approval boundaries. `production_deploy` can never be disabled."""
    requirements: bool = True   # after Product Manager + Business Analyst
    design: bool = True         # after Architects + UI/UX
    quality: bool = True        # after Review / QA / Security / Accessibility
    production_deploy: bool = True  # enforced True server-side


class RunCreate(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    idea: str = Field(min_length=10, max_length=8000)
    approvals: ApprovalPolicy = Field(default_factory=ApprovalPolicy)
    skip_agents: list[str] = Field(default_factory=list)
    target_url: str | None = Field(default=None, description="Optional running app URL for axe-core/Playwright scan")


class ArtifactOut(BaseModel):
    id: str
    run_id: str
    agent: str
    key: str
    title: str
    format: Literal["markdown", "json", "mermaid", "code", "yaml", "files", "html"]
    content: str
    version: int
    created_at: str
    modified_by: str | None = None


class ArtifactEdit(BaseModel):
    content: str = Field(min_length=1)
    note: str | None = None


class ApprovalOut(BaseModel):
    id: str
    run_id: str
    gate: str
    title: str
    status: Literal["pending", "approved", "rejected", "modified"]
    summary: str
    artifact_ids: list[str]
    comment: str | None = None
    decided_by: str | None = None
    created_at: str
    decided_at: str | None = None


class ApprovalDecide(BaseModel):
    decision: ApprovalDecision
    comment: str | None = Field(default=None, max_length=4000)
    decided_by: str = Field(default="human", max_length=100)
    edits: dict[str, str] = Field(default_factory=dict, description="artifact_id -> new content (for 'modify')")


class EventOut(BaseModel):
    id: int
    run_id: str
    ts: str
    level: Literal["info", "warn", "error"]
    agent: str | None
    kind: str
    message: str
    data: dict[str, Any] = Field(default_factory=dict)


class AgentRunOut(BaseModel):
    agent: str
    status: AgentStatus
    attempts: int = 0
    started_at: str | None = None
    finished_at: str | None = None
    error: str | None = None
    validation: list[str] = Field(default_factory=list)


class RunOut(BaseModel):
    id: str
    title: str
    idea: str
    status: RunStatus
    mode: str
    approvals: ApprovalPolicy
    plan: list[dict[str, Any]]
    agents: list[AgentRunOut]
    created_at: str
    updated_at: str
    error: str | None = None
