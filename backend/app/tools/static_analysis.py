"""Real static analysis for generated Python: quality, security, duplication, secrets, dependencies."""
from __future__ import annotations
import ast
import hashlib
import re

SECRET_PATTERNS = [
    ("AWS access key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("Private key block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("Generic API key/secret assignment", re.compile(r"(?i)(api[_-]?key|secret|passwd|password|token)\s*[:=]\s*['\"][A-Za-z0-9_\-/+=]{12,}['\"]")),
    ("Anthropic/OpenAI style key", re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}")),
]
PLACEHOLDER = re.compile(r"(?i)(changeme|example|placeholder|your[_-]|xxxx|<.*>|\$\{|os\.getenv|environ)")

DANGEROUS_CALLS = {
    "eval": ("CWE-95", "A03:2021-Injection", "high"),
    "exec": ("CWE-95", "A03:2021-Injection", "high"),
    "pickle.loads": ("CWE-502", "A08:2021-Software and Data Integrity Failures", "high"),
    "os.system": ("CWE-78", "A03:2021-Injection", "high"),
    "subprocess.call": ("CWE-78", "A03:2021-Injection", "medium"),
    "yaml.load": ("CWE-502", "A08:2021-Software and Data Integrity Failures", "medium"),
    "hashlib.md5": ("CWE-327", "A02:2021-Cryptographic Failures", "medium"),
    "hashlib.sha1": ("CWE-327", "A02:2021-Cryptographic Failures", "low"),
    "random.random": ("CWE-338", "A02:2021-Cryptographic Failures", "low"),
}

# Tiny built-in advisory list. NOT a live CVE feed: replace with pip-audit / OSV / Dependabot in CI.
KNOWN_VULNERABLE = {
    "django": ("<3.2", "Multiple CVEs in unsupported releases"),
    "flask": ("<2.2.5", "CVE-2023-30861 session cookie disclosure"),
    "requests": ("<2.31.0", "CVE-2023-32681 proxy header leak"),
    "pyyaml": ("<5.4", "CVE-2020-14343 arbitrary code execution"),
    "jinja2": ("<3.1.3", "CVE-2024-22195 XSS in xmlattr"),
    "urllib3": ("<1.26.18", "CVE-2023-45803 request body leak on redirect"),
}


def _dotted(n: ast.AST) -> str:
    if isinstance(n, ast.Name): return n.id
    if isinstance(n, ast.Attribute): return f"{_dotted(n.value)}.{n.attr}"
    return ""


def _complexity(fn: ast.AST) -> int:
    c = 1
    for n in ast.walk(fn):
        if isinstance(n, (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.With, ast.IfExp, ast.comprehension)):
            c += 1
        elif isinstance(n, ast.BoolOp):
            c += len(n.values) - 1
    return c


def scan_secrets(files: dict[str, str]) -> list[dict]:
    out = []
    for path, text in files.items():
        for i, line in enumerate(text.splitlines(), 1):
            for name, rx in SECRET_PATTERNS:
                m = rx.search(line)
                if m and not PLACEHOLDER.search(line):
                    out.append({"file": path, "line": i, "rule": "secret-detected", "title": f"Possible secret: {name}",
                                "severity": "critical", "cwe": "CWE-798", "owasp": "A07:2021-Identification and Authentication Failures",
                                "evidence": "[REDACTED]"})
    return out


def scan_dependencies(files: dict[str, str]) -> list[dict]:
    out = []
    for path, text in files.items():
        if not path.endswith("requirements.txt"):
            continue
        for line in text.splitlines():
            m = re.match(r"\s*([A-Za-z0-9_.\-]+)\s*(?:==|>=|<=|~=)\s*([0-9][0-9.]*)", line)
            if not m:
                continue
            name, ver = m.group(1).lower(), m.group(2)
            if name in KNOWN_VULNERABLE:
                bound = KNOWN_VULNERABLE[name][0][1:]
                if tuple(map(int, re.findall(r"\d+", ver))) < tuple(map(int, re.findall(r"\d+", bound))):
                    out.append({"file": path, "line": 0, "rule": "vulnerable-dependency", "title": f"{name} {ver}: {KNOWN_VULNERABLE[name][1]}",
                                "severity": "high", "cwe": "CWE-1104", "owasp": "A06:2021-Vulnerable and Outdated Components",
                                "evidence": line.strip()})
    return out


def analyze_python(files: dict[str, str]) -> dict:
    findings: list[dict] = []
    metrics = {"files": 0, "loc": 0, "functions": 0, "classes": 0, "max_complexity": 0, "docstring_coverage": 0.0}
    bodies: dict[str, list[str]] = {}
    documented = total_defs = 0

    def add(path, line, rule, title, sev, cat, fix, **extra):
        findings.append({"file": path, "line": line, "rule": rule, "title": title, "severity": sev,
                         "category": cat, "recommendation": fix, **extra})

    for path, src in files.items():
        if not path.endswith(".py"):
            continue
        metrics["files"] += 1
        metrics["loc"] += sum(1 for l in src.splitlines() if l.strip() and not l.strip().startswith("#"))
        try:
            tree = ast.parse(src)
        except SyntaxError as e:
            add(path, e.lineno or 0, "syntax-error", f"Syntax error: {e.msg}", "critical", "correctness", "Fix syntax")
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                metrics["functions"] += 1; total_defs += 1
                documented += 1 if ast.get_docstring(node) else 0
                cx = _complexity(node)
                metrics["max_complexity"] = max(metrics["max_complexity"], cx)
                length = (node.end_lineno or node.lineno) - node.lineno + 1
                if cx > 10:
                    add(path, node.lineno, "high-complexity", f"`{node.name}` cyclomatic complexity {cx} (>10)", "medium", "maintainability", "Split into smaller functions")
                if length > 60:
                    add(path, node.lineno, "long-function", f"`{node.name}` is {length} lines (>60)", "low", "maintainability", "Extract helpers")
                if len(node.args.args) > 6:
                    add(path, node.lineno, "too-many-params", f"`{node.name}` takes {len(node.args.args)} parameters", "low", "maintainability", "Introduce a parameter object")
                for d in node.args.defaults:
                    if isinstance(d, (ast.List, ast.Dict, ast.Set)):
                        add(path, node.lineno, "mutable-default", f"`{node.name}` has a mutable default argument", "medium", "correctness", "Use None and create inside")
                norm = ast.dump(ast.Module(body=node.body, type_ignores=[]))
                if length >= 6:
                    bodies.setdefault(hashlib.sha1(norm.encode()).hexdigest(), []).append(f"{path}:{node.lineno}:{node.name}")
                # performance: nested loops
                for sub in ast.walk(node):
                    if isinstance(sub, (ast.For, ast.While)):
                        for inner in ast.walk(sub):
                            if inner is not sub and isinstance(inner, (ast.For, ast.While)):
                                add(path, sub.lineno, "nested-loop", f"Nested loop in `{node.name}` (O(n²) risk)", "low", "performance", "Use a dict/set lookup or index")
                                break
            elif isinstance(node, ast.ClassDef):
                metrics["classes"] += 1; total_defs += 1
                documented += 1 if ast.get_docstring(node) else 0
            elif isinstance(node, ast.ExceptHandler):
                if node.type is None:
                    add(path, node.lineno, "bare-except", "Bare `except:` swallows all errors", "medium", "correctness", "Catch specific exceptions")
            elif isinstance(node, ast.Call):
                name = _dotted(node.func)
                if name in DANGEROUS_CALLS:
                    cwe, owasp, sev = DANGEROUS_CALLS[name]
                    add(path, node.lineno, "dangerous-call", f"Use of `{name}`", sev, "security", "Use a safe alternative", cwe=cwe, owasp=owasp)
                if name.endswith(".execute") and node.args and isinstance(node.args[0], (ast.JoinedStr, ast.BinOp)):
                    add(path, node.lineno, "sql-injection", "SQL built with string formatting", "high", "security", "Use parameterized queries", cwe="CWE-89", owasp="A03:2021-Injection")
                for kw in node.keywords:
                    if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                        add(path, node.lineno, "shell-true", "subprocess with shell=True", "high", "security", "Pass an argv list", cwe="CWE-78", owasp="A03:2021-Injection")
                    if kw.arg == "verify" and isinstance(kw.value, ast.Constant) and kw.value.value is False:
                        add(path, node.lineno, "tls-verify-off", "TLS verification disabled", "high", "security", "Remove verify=False", cwe="CWE-295", owasp="A02:2021-Cryptographic Failures")
            elif isinstance(node, ast.Assert) and "test" not in path:
                add(path, node.lineno, "assert-in-prod", "`assert` used in non-test code (stripped with -O)", "low", "correctness", "Raise an explicit exception")
    for locs in bodies.values():
        if len(locs) > 1:
            findings.append({"file": locs[0].split(":")[0], "line": int(locs[0].split(":")[1]), "rule": "duplicate-code",
                             "title": "Duplicate function bodies: " + ", ".join(locs), "severity": "low", "category": "duplication",
                             "recommendation": "Extract shared logic"})
    for f in scan_secrets(files):
        findings.append({**f, "category": "security", "recommendation": "Remove the secret, rotate it, load from a secret manager/env"})
    metrics["docstring_coverage"] = round(documented / total_defs, 2) if total_defs else 1.0
    return {"metrics": metrics, "findings": findings}


SEV_W = {"critical": 25, "high": 12, "medium": 5, "low": 1}


def quality_score(result: dict) -> dict:
    pen = {"security": 0, "correctness": 0, "maintainability": 0, "performance": 0, "duplication": 0}
    for f in result["findings"]:
        pen[f.get("category", "maintainability")] = pen.get(f.get("category", "maintainability"), 0) + SEV_W[f["severity"]]
    breakdown = {k: max(0, 100 - v) for k, v in pen.items()}
    doc_bonus = result["metrics"]["docstring_coverage"] * 5
    score = round(max(0, min(100, sum(breakdown.values()) / len(breakdown) * 0.95 + doc_bonus)))
    if any(f["severity"] == "critical" for f in result["findings"]):
        score = min(score, 59)
    elif any(f["severity"] == "high" for f in result["findings"]):
        score = min(score, 79)
    grade = "A" if score >= 90 else "B" if score >= 80 else "C" if score >= 70 else "D" if score >= 60 else "F"
    blocking = [f for f in result["findings"] if f["severity"] in ("critical", "high")]
    return {"score": score, "grade": grade, "breakdown": breakdown, "metrics": result["metrics"],
            "blocking_findings": len(blocking), "verdict": "changes_requested" if blocking else "approved"}
