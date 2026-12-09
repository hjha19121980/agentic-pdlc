"""Registry of deterministic simulated generators (used when no LLM key is configured)."""
from __future__ import annotations

from .offline_a import business_analyst, product_manager, solution_architect, technical_architect, ui_ux
from .offline_b import accessibility, code_review, development, devops, monitoring, qa, security
from .offline_common import Ctx

GENERATORS = {
    "product_manager": product_manager, "business_analyst": business_analyst, "solution_architect": solution_architect,
    "technical_architect": technical_architect, "ui_ux": ui_ux, "development": development, "code_review": code_review,
    "qa": qa, "security": security, "accessibility": accessibility, "devops": devops, "monitoring": monitoring,
}

__all__ = ["GENERATORS", "Ctx"]
