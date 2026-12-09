"""Reference implementation emitted by the simulated Development / QA agents (plain strings, no templating)."""

MODELS = '''"""Domain models and validation for the generated service."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


class ItemStatus(str, Enum):
    """Lifecycle states of an item."""

    DRAFT = "draft"
    ACTIVE = "active"
    DONE = "done"
    ARCHIVED = "archived"


class DomainError(Exception):
    """Base class for domain errors."""


class ValidationError(DomainError):
    """Input failed validation."""


class NotFoundError(DomainError):
    """Entity does not exist."""


class InvalidTransitionError(DomainError):
    """Lifecycle transition not allowed."""


class ForbiddenError(DomainError):
    """Actor lacks permission."""


def utcnow() -> str:
    """Return the current UTC time as ISO-8601."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def validate_title(title: str) -> str:
    """Validate and normalise an item title (3-120 characters)."""
    if not isinstance(title, str):
        raise ValidationError("title must be text")
    cleaned = " ".join(title.split())
    if not 3 <= len(cleaned) <= 120:
        raise ValidationError("title must be 3-120 characters")
    return cleaned


@dataclass
class Item:
    """A tracked work item."""

    title: str
    description: str = ""
    owner: str = "unassigned"
    status: ItemStatus = ItemStatus.DRAFT
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    created_at: str = field(default_factory=utcnow)

    def __post_init__(self) -> None:
        self.title = validate_title(self.title)
'''

REPOSITORY = '''"""Persistence port with a thread-safe in-memory adapter (swap for PostgreSQL in production)."""
from __future__ import annotations

import threading
from typing import Optional

from app.models import Item, NotFoundError


class InMemoryRepository:
    """Thread-safe in-memory item store."""

    def __init__(self) -> None:
        self._items: dict[str, Item] = {}
        self._lock = threading.Lock()

    def add(self, item: Item) -> Item:
        """Store an item."""
        with self._lock:
            self._items[item.id] = item
        return item

    def get(self, item_id: str) -> Item:
        """Return an item or raise NotFoundError."""
        with self._lock:
            found: Optional[Item] = self._items.get(item_id)
        if found is None:
            raise NotFoundError(f"item {item_id} not found")
        return found

    def list(self, status: Optional[str] = None, limit: int = 50) -> list[Item]:
        """List items, optionally filtered by status."""
        with self._lock:
            items = list(self._items.values())
        if status:
            items = [i for i in items if i.status.value == status]
        return items[: max(1, min(limit, 200))]
'''

SERVICE = '''"""Business rules: lifecycle state machine, role checks and audit trail."""
from __future__ import annotations

from app.models import (ForbiddenError, InvalidTransitionError, Item, ItemStatus,
                        ValidationError, utcnow)
from app.repository import InMemoryRepository

ALLOWED = {
    ItemStatus.DRAFT: {ItemStatus.ACTIVE},
    ItemStatus.ACTIVE: {ItemStatus.DONE},
    ItemStatus.DONE: {ItemStatus.ACTIVE},  # manager only
}
WRITE_ROLES = {"admin", "manager", "contributor"}
MANAGER_ROLES = {"admin", "manager"}


class ItemService:
    """Application service for items."""

    def __init__(self, repo: InMemoryRepository | None = None) -> None:
        self.repo = repo or InMemoryRepository()
        self.audit: list[dict] = []

    def _record(self, item: Item, actor: str, action: str, old: str | None, new: str | None) -> None:
        self.audit.append({"item_id": item.id, "actor": actor, "action": action,
                           "old": old, "new": new, "at": utcnow()})

    def create(self, title: str, actor: str, role: str, description: str = "") -> Item:
        """Create an item (contributor or above)."""
        if role not in WRITE_ROLES:
            raise ForbiddenError(f"role '{role}' cannot create items")
        item = self.repo.add(Item(title=title, description=description, owner=actor))
        self._record(item, actor, "created", None, item.status.value)
        return item

    def transition(self, item_id: str, to: str, actor: str, role: str) -> Item:
        """Move an item through its lifecycle, enforcing business rules."""
        if role not in WRITE_ROLES:
            raise ForbiddenError(f"role '{role}' cannot modify items")
        try:
            target = ItemStatus(to)
        except ValueError as exc:
            raise ValidationError(f"unknown status '{to}'") from exc
        item = self.repo.get(item_id)
        if target is ItemStatus.ARCHIVED:
            if role not in MANAGER_ROLES:
                raise ForbiddenError("only managers can archive")
        elif target not in ALLOWED.get(item.status, set()):
            raise InvalidTransitionError(f"{item.status.value} -> {target.value} not allowed")
        elif item.status is ItemStatus.DONE and role not in MANAGER_ROLES:
            raise ForbiddenError("only managers can reopen completed items")
        old = item.status.value
        item.status = target
        self._record(item, actor, "transitioned", old, target.value)
        return item

    def history(self, item_id: str) -> list[dict]:
        """Return the audit trail of an item."""
        self.repo.get(item_id)
        return [e for e in self.audit if e["item_id"] == item_id]
'''

MAIN = '''"""FastAPI entrypoint. Identity comes from X-User / X-Role headers in this reference build;
replace `current_actor` with OIDC/JWT validation before production."""
from __future__ import annotations

from fastapi import Depends, FastAPI, Header
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.models import (DomainError, ForbiddenError, InvalidTransitionError,
                        NotFoundError, ValidationError)
from app.service import ItemService

app = FastAPI(title="Generated service", version="1.0.0")
service = ItemService()
STATUS = {ValidationError: 422, NotFoundError: 404, InvalidTransitionError: 409, ForbiddenError: 403}


class ItemCreate(BaseModel):
    """Request body for item creation."""

    title: str = Field(min_length=3, max_length=120)
    description: str = Field(default="", max_length=4000)


class Transition(BaseModel):
    """Request body for a lifecycle transition."""

    to: str


def current_actor(x_user: str = Header(default="anonymous"), x_role: str = Header(default="viewer")) -> tuple[str, str]:
    """Resolve the caller (placeholder for OIDC)."""
    return x_user, x_role


@app.exception_handler(DomainError)
async def domain_error_handler(_request, exc: DomainError):
    """Map domain errors to HTTP responses without leaking internals."""
    code = STATUS.get(type(exc), 400)
    return JSONResponse(status_code=code, content={"error": {"code": type(exc).__name__, "message": str(exc)}})


@app.get("/health")
def health() -> dict:
    """Liveness/readiness probe."""
    return {"status": "ok"}


@app.post("/api/v1/items", status_code=201)
def create_item(body: ItemCreate, actor=Depends(current_actor)):
    """Create an item."""
    return service.create(body.title, actor[0], actor[1], body.description)


@app.get("/api/v1/items")
def list_items(status: str | None = None, limit: int = 50):
    """List items."""
    return service.repo.list(status, limit)


@app.get("/api/v1/items/{item_id}")
def get_item(item_id: str):
    """Fetch a single item."""
    return service.repo.get(item_id)


@app.post("/api/v1/items/{item_id}/transition")
def transition(item_id: str, body: Transition, actor=Depends(current_actor)):
    """Change the lifecycle status of an item."""
    return service.transition(item_id, body.to, actor[0], actor[1])


@app.get("/api/v1/items/{item_id}/history")
def history(item_id: str):
    """Audit history of an item."""
    return service.history(item_id)
'''

TEST_MODELS = '''import unittest

from app.models import Item, ValidationError, validate_title


class TestModels(unittest.TestCase):
    def test_title_trimmed(self):
        self.assertEqual(validate_title("  Hello   world "), "Hello world")

    def test_title_too_short(self):
        with self.assertRaises(ValidationError):
            validate_title("ab")

    def test_title_too_long(self):
        with self.assertRaises(ValidationError):
            validate_title("x" * 121)

    def test_item_defaults(self):
        item = Item(title="Valid title")
        self.assertEqual(item.status.value, "draft")
        self.assertTrue(item.id)


if __name__ == "__main__":
    unittest.main()
'''

TEST_SERVICE = '''import unittest

from app.models import ForbiddenError, InvalidTransitionError, NotFoundError
from app.service import ItemService


class TestItemService(unittest.TestCase):
    def setUp(self):
        self.svc = ItemService()

    def test_create_and_audit(self):
        item = self.svc.create("Write spec", "ann", "contributor")
        self.assertEqual(item.status.value, "draft")
        self.assertEqual(self.svc.history(item.id)[0]["action"], "created")

    def test_viewer_cannot_create(self):
        with self.assertRaises(ForbiddenError):
            self.svc.create("Nope nope", "bob", "viewer")

    def test_lifecycle(self):
        item = self.svc.create("Lifecycle", "ann", "contributor")
        self.svc.transition(item.id, "active", "ann", "contributor")
        self.svc.transition(item.id, "done", "ann", "contributor")
        self.assertEqual(self.svc.repo.get(item.id).status.value, "done")

    def test_invalid_transition(self):
        item = self.svc.create("Skip ahead", "ann", "contributor")
        with self.assertRaises(InvalidTransitionError):
            self.svc.transition(item.id, "done", "ann", "contributor")

    def test_only_manager_reopens(self):
        item = self.svc.create("Reopen me", "ann", "contributor")
        self.svc.transition(item.id, "active", "ann", "contributor")
        self.svc.transition(item.id, "done", "ann", "contributor")
        with self.assertRaises(ForbiddenError):
            self.svc.transition(item.id, "active", "ann", "contributor")
        self.svc.transition(item.id, "active", "mgr", "manager")

    def test_not_found(self):
        with self.assertRaises(NotFoundError):
            self.svc.history("missing")


if __name__ == "__main__":
    unittest.main()
'''

TEST_ACCEPTANCE = '''import unittest

from app.models import ForbiddenError, ValidationError
from app.service import ItemService


class TestAcceptance(unittest.TestCase):
    """Generated from acceptance criteria (US-1, US-2, US-4, US-5)."""

    def setUp(self):
        self.svc = ItemService()

    def test_us1_empty_title_rejected(self):
        with self.assertRaises(ValidationError):
            self.svc.create("", "ann", "contributor")
        self.assertEqual(self.svc.repo.list(), [])

    def test_us2_done_item_not_reopened_by_contributor(self):
        item = self.svc.create("Finish me", "ann", "contributor")
        self.svc.transition(item.id, "active", "ann", "contributor")
        self.svc.transition(item.id, "done", "ann", "contributor")
        with self.assertRaises(ForbiddenError):
            self.svc.transition(item.id, "active", "ann", "contributor")

    def test_us4_viewer_read_only(self):
        with self.assertRaises(ForbiddenError):
            self.svc.create("Viewer item", "vic", "viewer")

    def test_us5_history_has_actor_and_timestamp(self):
        item = self.svc.create("Audited item", "ann", "contributor")
        event = self.svc.history(item.id)[0]
        self.assertEqual(event["actor"], "ann")
        self.assertTrue(event["at"])


if __name__ == "__main__":
    unittest.main()
'''

TEST_API = '''import unittest

try:
    from fastapi.testclient import TestClient
    from app.main import app
    HAVE = True
except Exception:  # fastapi/httpx not installed in the sandbox
    HAVE = False


@unittest.skipUnless(HAVE, "fastapi/httpx not available in sandbox")
class TestApi(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health(self):
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})

    def test_create_requires_write_role(self):
        r = self.client.post("/api/v1/items", json={"title": "Hello"}, headers={"x-role": "viewer"})
        self.assertEqual(r.status_code, 403)

    def test_create_and_get(self):
        r = self.client.post("/api/v1/items", json={"title": "Hello"}, headers={"x-role": "contributor", "x-user": "ann"})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(self.client.get(f"/api/v1/items/{r.json()['id']}").status_code, 200)

    def test_validation_error(self):
        r = self.client.post("/api/v1/items", json={"title": "x"}, headers={"x-role": "contributor"})
        self.assertEqual(r.status_code, 422)


if __name__ == "__main__":
    unittest.main()
'''

SOURCE = {"app/__init__.py": "", "app/models.py": MODELS, "app/repository.py": REPOSITORY, "app/service.py": SERVICE, "app/main.py": MAIN,
          "requirements.txt": "fastapi>=0.115\nuvicorn>=0.30\npydantic>=2.7\n"}
UNIT_TESTS = {"tests/__init__.py": "", "tests/test_models.py": TEST_MODELS, "tests/test_service.py": TEST_SERVICE}
QA_SCRIPTS = {"tests/test_acceptance.py": TEST_ACCEPTANCE, "tests/test_api_contract.py": TEST_API}
