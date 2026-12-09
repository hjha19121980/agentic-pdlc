from __future__ import annotations
import os
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


@dataclass
class Settings:
    anthropic_api_key: str = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", ""))
    model: str = field(default_factory=lambda: os.getenv("PDLC_MODEL", "claude-sonnet-5-5"))
    db_path: str = field(default_factory=lambda: os.getenv("PDLC_DB_PATH", str(BASE_DIR / "data" / "pdlc.db")))
    sandbox_timeout: int = field(default_factory=lambda: int(os.getenv("PDLC_SANDBOX_TIMEOUT", "30")))
    max_retries: int = field(default_factory=lambda: int(os.getenv("PDLC_MAX_RETRIES", "2")))
    cors_origins: list[str] = field(
        default_factory=lambda: [o.strip() for o in os.getenv("PDLC_CORS_ORIGINS", "http://localhost:4200").split(",") if o.strip()]
    )
    api_key: str = field(default_factory=lambda: os.getenv("PDLC_API_KEY", ""))

    @property
    def llm_mode(self) -> str:
        return "llm" if self.anthropic_api_key else "simulated"


def load_env_file() -> None:
    """Minimal .env loader (no extra dependency)."""
    p = BASE_DIR / ".env"
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.split("#")[0].strip())


load_env_file()
settings = Settings()
