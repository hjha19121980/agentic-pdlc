"""LLM access. Real Claude calls when ANTHROPIC_API_KEY is set; otherwise agents use the deterministic
simulated generators in agents/offline.py (clearly labelled as 'simulated' in the UI and artifacts)."""
from __future__ import annotations
import re
from .config import settings

_client = None


def available() -> bool:
    return bool(settings.anthropic_api_key)


def complete(system: str, user: str, max_tokens: int = 16000) -> str:
    global _client
    import anthropic
    if _client is None:
        _client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    with _client.messages.stream(model=settings.model, max_tokens=max_tokens, system=system,
                                 messages=[{"role": "user", "content": user}]) as s:
        return s.get_final_text()


SECTION = re.compile(r"^=== ARTIFACT: ([a-z0-9_]+) ===\s*$", re.M)
MSG = re.compile(r"^=== MESSAGE to:([a-z_]+) ===\s*$", re.M)


def parse_sections(text: str) -> tuple[dict[str, str], list[tuple[str, str]]]:
    """Split LLM output into {artifact_key: content} and [(recipient, message)]."""
    marks = sorted([(m.start(), m.end(), "A", m.group(1)) for m in SECTION.finditer(text)] +
                   [(m.start(), m.end(), "M", m.group(1)) for m in MSG.finditer(text)])
    arts: dict[str, str] = {}
    msgs: list[tuple[str, str]] = []
    for i, (_, end, kind, name) in enumerate(marks):
        stop = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        body = text[end:stop].strip()
        body = re.sub(r"^```[a-zA-Z]*\n|\n```$", "", body).strip()  # strip a wrapping code fence
        (arts.__setitem__(name, body) if kind == "A" else msgs.append((name, body)))
    return arts, msgs
