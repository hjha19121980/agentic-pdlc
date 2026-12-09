"""Accessibility checks.

* `static_html_checks` – deterministic, built-in checks over HTML (always available). Automated, partial coverage.
* `axe_scan` – real axe-core run via Playwright when `playwright` is installed and a URL or HTML is supplied.
* `MANUAL_CHECKS` – WCAG 2.2 AA criteria that automated tools cannot decide; always reported as 'needs manual test'.
"""
from __future__ import annotations
import re
import tempfile
from html.parser import HTMLParser
from pathlib import Path

AXE_CDN = "https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.10.2/axe.min.js"

# (criterion, name, level)
MANUAL_CHECKS = [
    ("1.2.1", "Audio-only and Video-only (Prerecorded)", "A"), ("1.2.2", "Captions (Prerecorded)", "A"),
    ("1.3.3", "Sensory Characteristics", "A"), ("1.4.1", "Use of Color", "A"),
    ("1.4.13", "Content on Hover or Focus", "AA"), ("2.1.1", "Keyboard (full operability)", "A"),
    ("2.1.2", "No Keyboard Trap", "A"), ("2.4.3", "Focus Order", "A"), ("2.4.7", "Focus Visible", "AA"),
    ("2.4.11", "Focus Not Obscured (Minimum) [2.2]", "AA"), ("2.5.7", "Dragging Movements [2.2]", "AA"),
    ("2.5.8", "Target Size (Minimum) [2.2]", "AA"), ("3.2.6", "Consistent Help [2.2]", "A"),
    ("3.3.7", "Redundant Entry [2.2]", "A"), ("3.3.8", "Accessible Authentication (Minimum) [2.2]", "AA"),
    ("4.1.3", "Status Messages (screen-reader announcement)", "AA"),
    ("*", "Screen-reader walkthrough (NVDA/JAWS/VoiceOver)", "AA"),
]


class _P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags: list[tuple[str, dict, int]] = []
        self.ids: list[str] = []
        self.label_for: set[str] = set()
        self.title = ""
        self._in_title = False
        self.headings: list[int] = []
        self.text_stack: list[tuple[str, dict, list[str]]] = []
        self.empty_interactive: list[tuple[str, int]] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.append((tag, a, self.getpos()[0]))
        if "id" in a: self.ids.append(a["id"])
        if tag == "label" and "for" in a: self.label_for.add(a["for"])
        if tag == "title": self._in_title = True
        if re.fullmatch(r"h[1-6]", tag): self.headings.append(int(tag[1]))
        if tag in ("a", "button"): self.text_stack.append((tag, a, []))

    def handle_endtag(self, tag):
        if tag == "title": self._in_title = False
        if tag in ("a", "button") and self.text_stack:
            t, a, buf = self.text_stack.pop()
            if not "".join(buf).strip() and not (a.get("aria-label") or a.get("aria-labelledby") or a.get("title")):
                self.empty_interactive.append((t, self.getpos()[0]))

    def handle_data(self, data):
        if self._in_title: self.title += data
        for _, _, buf in self.text_stack: buf.append(data)


def static_html_checks(html: str, fragment: bool = False) -> list[dict]:
    """fragment=True skips document-level checks (title, lang, landmarks, skip link, viewport, h1) for component templates."""
    p = _P()
    p.feed(html)
    out: list[dict] = []

    def add(sc, name, sev, msg, line=0, fix=""):
        out.append({"criterion": sc, "name": name, "severity": sev, "message": msg, "line": line, "remediation": fix, "source": "automated-static"})

    tags = {t for t, _, _ in p.tags}
    html_attrs = next((a for t, a, _ in p.tags if t == "html"), {})
    if not fragment and "html" in tags and not html_attrs.get("lang"):
        add("3.1.1", "Language of Page", "serious", "<html> has no lang attribute", fix='Add <html lang="en">')
    if not fragment and not p.title.strip():
        add("2.4.2", "Page Titled", "serious", "Document has no <title>", fix="Add a descriptive <title>")
    if not fragment and not ({"main"} & tags or any(a.get("role") == "main" for _, a, _ in p.tags)):
        add("1.3.1", "Info and Relationships", "moderate", "No <main> landmark", fix="Wrap primary content in <main>")
    if not fragment and not any(t == "a" and "skip" in (a.get("class", "") + a.get("href", "")).lower() for t, a, _ in p.tags):
        add("2.4.1", "Bypass Blocks", "moderate", "No skip-to-content link found", fix='Add <a href="#main" class="skip">Skip to content</a>')
    for t, a, line in p.tags:
        if t == "img" and "alt" not in a:
            add("1.1.1", "Non-text Content", "critical", "<img> missing alt", line, 'Add alt text (alt="" if decorative)')
        if t in ("input", "select", "textarea") and a.get("type") not in ("hidden", "submit", "button", "reset", "image"):
            if not (a.get("aria-label") or a.get("aria-labelledby") or a.get("title") or (a.get("id") and a["id"] in p.label_for)):
                add("3.3.2", "Labels or Instructions", "critical", f"<{t}> has no accessible name/label", line, "Associate a <label for> or aria-label")
        if t in ("div", "span") and ("onclick" in a) and not a.get("role"):
            add("4.1.2", "Name, Role, Value", "serious", f"<{t}> with click handler has no role", line, "Use <button> or add role+tabindex+key handlers")
        if t == "a" and not a.get("href"):
            add("2.1.1", "Keyboard", "serious", "<a> without href is not keyboard focusable", line, "Add href or use <button>")
        if "tabindex" in a and a["tabindex"].lstrip("-").isdigit() and int(a["tabindex"]) > 0:
            add("2.4.3", "Focus Order", "serious", "Positive tabindex disrupts focus order", line, "Use tabindex=0 or -1 only")
        if t == "table" and not any(tt == "th" for tt, _, _ in p.tags):
            add("1.3.1", "Info and Relationships", "serious", "<table> without header cells", line, "Use <th scope>")
    for tg, line in p.empty_interactive:
        add("4.1.2" if tg == "button" else "2.4.4", "Name, Role, Value" if tg == "button" else "Link Purpose", "critical", f"<{tg}> has no accessible name", line, "Add visible text or aria-label")
    dup = {i for i in p.ids if p.ids.count(i) > 1}
    for d in dup:
        add("4.1.1", "Parsing / unique ids", "moderate", f"Duplicate id '{d}'", fix="Make ids unique")
    if p.headings:
        if not fragment and p.headings.count(1) != 1:
            add("1.3.1", "Info and Relationships", "moderate", f"Expected exactly one <h1>, found {p.headings.count(1)}", fix="Use one h1")
        for prev, cur in zip(p.headings, p.headings[1:]):
            if cur - prev > 1:
                add("1.3.1", "Info and Relationships", "moderate", f"Heading level skipped (h{prev}→h{cur})", fix="Do not skip levels")
                break
    if not fragment and "viewport" not in " ".join(a.get("name", "") for t, a, _ in p.tags if t == "meta"):
        add("1.4.10", "Reflow", "moderate", "No responsive viewport meta tag", fix='<meta name="viewport" content="width=device-width, initial-scale=1">')
    return out


def contrast_ratio(fg: str, bg: str) -> float:
    def lum(h: str) -> float:
        h = h.lstrip("#")
        if len(h) == 3: h = "".join(c * 2 for c in h)
        r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
        f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)
    a, b = sorted((lum(fg), lum(bg)), reverse=True)
    return round((a + 0.05) / (b + 0.05), 2)


def contrast_checks(tokens: dict) -> list[dict]:
    """Check design-system colour tokens: pairs like text/background, primary/onPrimary."""
    out = []
    colors = tokens.get("colors", {}) if isinstance(tokens, dict) else {}
    pairs = [("text", "background"), ("onPrimary", "primary"), ("textMuted", "background"), ("onSurface", "surface"), ("text", "surface")]
    for fg, bg in pairs:
        if fg in colors and bg in colors:
            try:
                r = contrast_ratio(colors[fg], colors[bg])
            except Exception:
                continue
            if r < 4.5:
                out.append({"criterion": "1.4.3", "name": "Contrast (Minimum)", "severity": "serious", "line": 0,
                            "message": f"{fg} on {bg} contrast {r}:1 < 4.5:1", "remediation": "Darken/lighten token", "source": "automated-static"})
    return out


def axe_scan(url: str | None = None, html: str | None = None, timeout_ms: int = 30000) -> dict:
    """Run axe-core in Chromium via Playwright. Returns {available, violations, error}."""
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except Exception:
        return {"available": False, "reason": "playwright not installed (pip install playwright && playwright install chromium)", "violations": []}
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            if url:
                page.goto(url, timeout=timeout_ms)
            else:
                with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
                    f.write(html or "")
                page.goto(Path(f.name).as_uri(), timeout=timeout_ms)
            page.add_script_tag(url=AXE_CDN)
            res = page.evaluate("async () => await axe.run(document, {runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
            browser.close()
        v = [{"criterion": ",".join(t for t in x.get("tags", []) if t.startswith("wcag") and t[4:].isdigit()) or x["id"],
              "name": x["id"], "severity": x.get("impact") or "moderate", "message": x["help"], "line": 0,
              "remediation": x.get("helpUrl", ""), "nodes": len(x.get("nodes", [])), "source": "automated-axe-core"} for x in res.get("violations", [])]
        return {"available": True, "violations": v, "incomplete": len(res.get("incomplete", []))}
    except Exception as e:  # network (CDN) / browser not installed
        return {"available": False, "reason": f"axe/playwright run failed: {type(e).__name__}: {str(e)[:200]}", "violations": []}
