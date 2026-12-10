# Python coding standard (baseline)

Applies to: `*.py`. Precedence: the repository's own config (ruff/flake8/black/pyproject, team guide) overrides this file.
Severity: **MUST** = block the review, **SHOULD** = medium finding, **MAY** = suggestion.

## Style & structure
- **PY-1 (MUST)** Follow PEP 8; format with the project's formatter (black/ruff format). Do not reformat untouched code.
- **PY-2 (SHOULD)** snake_case for functions/variables, PascalCase for classes, UPPER_CASE for constants; modules short and lowercase.
- **PY-3 (SHOULD)** Type-hint public functions and return values; run mypy/pyright if the project uses it.
- **PY-4 (SHOULD)** Functions do one thing (≈ ≤ 40 lines, ≤ 5 parameters); prefer composition; no deep nesting (> 3 levels).
- **PY-5 (SHOULD)** Docstrings on public modules, classes and functions (purpose, args, returns, raises).

## Correctness & safety
- **PY-6 (MUST)** No mutable default arguments (`def f(x=[])`); no bare `except:`; never swallow exceptions silently.
- **PY-7 (MUST)** No `eval`/`exec`/`pickle.loads`/`yaml.load` on untrusted data; no `shell=True` with user input; parameterised SQL only.
- **PY-8 (MUST)** No secrets, tokens or passwords in code; read configuration from environment or a secret manager.
- **PY-9 (SHOULD)** Use context managers for files, locks and connections; use `pathlib`; specify `encoding="utf-8"` when opening text files.
- **PY-10 (SHOULD)** Raise specific exceptions; use `logging` (not `print`) with levels; never log secrets or personal data.
- **PY-11 (SHOULD)** Validate external input at the boundary (pydantic/dataclasses/schema); keep I/O out of pure logic.

## Testing & tooling
- **PY-12 (MUST)** Every business rule has a unit test (pytest preferred); tests are deterministic and independent; fix failing tests before finishing.
- **PY-13 (SHOULD)** Pin dependencies (lock file / requirements with versions); run `pip-audit` or `pdlc_tools.py deps`.
- **PY-14 (MAY)** Use `__all__`, `dataclass(frozen=True)` and `enum` where they clarify intent.

Tools: `ruff` or `flake8`, `black`, `mypy`, `pytest`, `pip-audit`, `python .pdlc/tools/pdlc_tools.py review .`
