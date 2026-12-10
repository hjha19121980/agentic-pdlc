"""Personal-data (PII) pattern scan – stdlib only. Values are NEVER returned: evidence is always redacted.

This is a screening aid for the Privacy & Compliance agent, not a legal assessment and not a complete DLP product.
"""
from __future__ import annotations
import re

_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE = re.compile(r"(?<![\w.])\+?\d{1,3}[\s.-]?\(?\d{2,4}\)?[\s.-]?\d{3,4}[\s.-]?\d{3,4}(?![\w.])")
_IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){3,7}(?:\s?[A-Z0-9]{1,3})?\b")
_CARD = re.compile(r"\b(?:\d[ -]?){13,19}\b")
_SSN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
# Field / column / property names that usually hold personal data
_FIELDS = re.compile(r"\b(first_?name|last_?name|full_?name|surname|date_?of_?birth|dob|birth_?date|email(?:_?address)?|phone(?:_?number)?|mobile|"
                     r"address(?:_?line\d?)?|postcode|zip_?code|passport(?:_?no|_?number)?|national_?id|ssn|tax_?id|iban|card_?number|cvv|"
                     r"ip_?address|geo_?location|latitude|longitude|diagnosis|medical|health|biometric|religion|ethnic\w*|gender)\b", re.I)
_SENSITIVE = {"diagnosis", "medical", "health", "biometric", "religion", "gender", "passport", "passport_no", "passport_number", "national_id", "ssn", "cvv", "card_number"}
_LOG_PII = re.compile(r"(log(?:ger)?\.\w+|console\.\w+|print|println|printf|fmt\.Print\w*|System\.out\.\w+)\s*\(.*\b(email|phone|password|ssn|card|passport|dob|address|token)\b", re.I)
PLACEHOLDER = re.compile(r"example\.(com|org|net)|test@|user@|foo@|bar@|@localhost|0000|1234567|xxx|<[^>]+>|\$\{|\{\{", re.I)


def _luhn(digits: str) -> bool:
    s, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d = d * 2 - 9 if d * 2 > 9 else d * 2
        s += d
        alt = not alt
    return s % 10 == 0


def scan_pii(files: dict[str, str]) -> list[dict]:
    out: list[dict] = []
    for path, text in files.items():
        for i, line in enumerate(text.splitlines(), 1):
            if len(line) > 2000:
                continue

            def add(cat: str, rule: str, title: str, sev: str, regime: str) -> None:
                out.append({"file": path, "line": i, "category": cat, "rule": rule, "title": title, "severity": sev, "regime_hint": regime, "evidence": "[REDACTED]"})

            placeholder = bool(PLACEHOLDER.search(line))
            if _LOG_PII.search(line):
                add("logging", "pii-in-log", "Personal or credential data may be written to logs", "high", "GDPR Art. 5(1)(c)/32 · PCI-DSS 3.x/10.x")
            if not placeholder:
                if _EMAIL.search(line):
                    add("contact", "email-literal", "Email address literal in code/data", "medium", "GDPR")
                if _IBAN.search(line):
                    add("financial", "iban-literal", "IBAN-like value in code/data", "high", "GDPR · PSD2")
                if _SSN.search(line):
                    add("identifier", "ssn-literal", "SSN-like identifier in code/data", "high", "GDPR · US state privacy laws")
                for m in _CARD.finditer(line):
                    digits = re.sub(r"\D", "", m.group())
                    if 13 <= len(digits) <= 19 and _luhn(digits):
                        add("financial", "card-literal", "Payment-card number (Luhn-valid) in code/data", "critical", "PCI-DSS")
                        break
                if _PHONE.search(line) and not re.search(r"\b(version|v\d|port|timeout|ms|sec)\b", line, re.I):
                    add("contact", "phone-literal", "Phone-number-like value in code/data", "low", "GDPR")
            f = _FIELDS.search(line)
            if f and re.search(r"(:|=|\bcolumn\b|\bfield\b|\bprivate\b|\bpublic\b|\bString\b|\bstr\b|\bvarchar\b|\bCREATE\b|\bdef\b|\bfunc\b|`)", line, re.I) and not line.lstrip().startswith(("#", "//", "*")):
                name = f.group(1).lower()
                add("sensitive-field" if name in _SENSITIVE else "personal-field", "personal-data-field",
                    f"Personal-data field '{name}' – confirm purpose, retention, access control and encryption", "medium" if name in _SENSITIVE else "info", "GDPR · HIPAA if health data")
    return out


def summarise(findings: list[dict]) -> dict:
    by_cat: dict[str, int] = {}
    for f in findings:
        by_cat[f["category"]] = by_cat.get(f["category"], 0) + 1
    files = sorted({f["file"] for f in findings})
    return {"total": len(findings), "by_category": by_cat, "files_with_findings": files[:200]}
