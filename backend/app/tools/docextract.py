"""Extract readable text from Office files – stdlib only (zipfile + ElementTree).

Supports .docx (paragraphs, headings, lists, tables), .xlsx (every sheet as a Markdown table), .pptx (slide text + notes),
and plain text formats (.txt .md .csv .tsv .json .yaml .yml .xml .html). Legacy binary formats (.doc, .xls, .ppt) and
password-protected files are NOT supported – the caller gets a clear error telling the user to "Save As" the modern format.
Images, charts, comments and tracked-change history are not extracted (counted and reported as warnings).
"""
from __future__ import annotations
import csv
import io
import os
import re
import xml.etree.ElementTree as ET
import zipfile

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
PR = "{http://schemas.openxmlformats.org/package/2006/relationships}"

MAX_FILE_BYTES = 50_000_000        # input file
MAX_PART_BYTES = 40_000_000        # any single XML part after decompression
MAX_TOTAL_UNZIPPED = 200_000_000   # zip-bomb guard
MAX_ROWS, MAX_COLS = 1000, 60      # per sheet
TEXT_EXT = {".txt", ".md", ".csv", ".tsv", ".json", ".yaml", ".yml", ".xml", ".html", ".htm", ".log", ".rst"}


class ExtractError(Exception):
    pass


def _xml(z: zipfile.ZipFile, name: str) -> ET.Element:
    info = z.getinfo(name)
    if info.file_size > MAX_PART_BYTES:
        raise ExtractError(f"'{name}' is too large to read safely")
    data = z.read(name)
    if b"<!DOCTYPE" in data[:4096].upper() or b"<!ENTITY" in data[:4096].upper():
        raise ExtractError(f"'{name}' contains a DTD/entity declaration – refusing to parse (unsafe XML)")
    try:
        return ET.fromstring(data)
    except ET.ParseError as e:
        raise ExtractError(f"'{name}' is not valid XML: {e}") from e


def _open_zip(path: str) -> zipfile.ZipFile:
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile as e:
        with open(path, "rb") as fh:
            head = fh.read(8)
        if head.startswith(b"\xd0\xcf\x11\xe0"):
            raise ExtractError("This is a legacy binary Office file or a password-protected/encrypted file. Open it in Office and 'Save As' .docx / .xlsx / .pptx (without a password), or export to PDF.") from e
        raise ExtractError("Not a valid Office Open XML file (zip container is corrupt).") from e
    if sum(i.file_size for i in z.infolist()) > MAX_TOTAL_UNZIPPED:
        raise ExtractError("File expands to an unreasonable size – refusing to read it.")
    return z


def _cell_escape(s: str) -> str:
    return s.replace("|", "\\|").replace("\r", " ").replace("\n", "<br>").strip()


def _md_table(rows: list[list[str]]) -> str:
    rows = [r for r in rows if any(c.strip() for c in r)]
    if not rows:
        return ""
    width = max(len(r) for r in rows)
    rows = [r + [""] * (width - len(r)) for r in rows]
    out = ["| " + " | ".join(_cell_escape(c) for c in rows[0]) + " |", "|" + "---|" * width]
    out += ["| " + " | ".join(_cell_escape(c) for c in r) + " |" for r in rows[1:]]
    return "\n".join(out)


# ---------------------------------------------------------------- docx
def _para_text(p: ET.Element) -> str:
    parts = []
    for n in p.iter():
        if n.tag == W + "t" and n.text:
            parts.append(n.text)
        elif n.tag == W + "tab":
            parts.append("\t")
        elif n.tag in (W + "br", W + "cr"):
            parts.append("\n")
    return "".join(parts)


def _docx(path: str, warnings: list[str]) -> str:
    with _open_zip(path) as z:
        if "word/document.xml" not in z.namelist():
            raise ExtractError("word/document.xml not found – not a .docx file")
        root = _xml(z, "word/document.xml")
        media = [n for n in z.namelist() if n.startswith("word/media/")]
        if media:
            warnings.append(f"{len(media)} embedded image(s) not extracted – describe or attach them separately")
        if "word/comments.xml" in z.namelist():
            warnings.append("document has comments (not extracted)")
    body = root.find(W + "body")
    out: list[str] = []

    def para(p: ET.Element) -> None:
        text = _para_text(p).strip()
        if not text:
            return
        style = ""
        ppr = p.find(W + "pPr")
        if ppr is not None:
            st = ppr.find(W + "pStyle")
            if st is not None:
                style = st.get(W + "val", "")
            numpr = ppr.find(W + "numPr")
        else:
            numpr = None
        m = re.match(r"(?i)heading\s*([1-6])", style)
        if style.lower() == "title":
            out.append("# " + text)
        elif m:
            out.append("#" * int(m.group(1)) + " " + text)
        elif numpr is not None or style.lower().startswith("list"):
            out.append("- " + text)
        else:
            out.append(text)

    def table(t: ET.Element) -> None:
        rows = []
        for tr in t.findall(W + "tr"):
            rows.append([" ".join(_para_text(p).strip() for p in tc.iter(W + "p") if _para_text(p).strip()) for tc in tr.findall(W + "tc")])
        md = _md_table(rows)
        if md:
            out.append(md)

    for child in (body if body is not None else []):
        if child.tag == W + "p":
            para(child)
        elif child.tag == W + "tbl":
            table(child)
        elif child.tag == W + "sdt":  # content controls
            for p in child.iter(W + "p"):
                para(p)
    return "\n\n".join(out)


# ---------------------------------------------------------------- xlsx
def _col_index(ref: str) -> int:
    letters = re.match(r"[A-Z]+", ref)
    n = 0
    for ch in (letters.group() if letters else "A"):
        n = n * 26 + ord(ch) - 64
    return n - 1


def _xlsx(path: str, warnings: list[str]) -> str:
    with _open_zip(path) as z:
        names = z.namelist()
        if "xl/workbook.xml" not in names:
            raise ExtractError("xl/workbook.xml not found – not an .xlsx file")
        shared: list[str] = []
        if "xl/sharedStrings.xml" in names:
            for si in _xml(z, "xl/sharedStrings.xml").iter(S + "si"):
                shared.append("".join(t.text or "" for t in si.iter(S + "t")))
        wb = _xml(z, "xl/workbook.xml")
        rels = {r.get("Id"): r.get("Target") for r in _xml(z, "xl/_rels/workbook.xml.rels").iter(PR + "Relationship")} if "xl/_rels/workbook.xml.rels" in names else {}
        out: list[str] = []
        for sh in wb.iter(S + "sheet"):
            name = sh.get("name", "Sheet")
            target = rels.get(sh.get(R + "id"), "")
            part = ("xl/" + target.lstrip("/").removeprefix("xl/")) if target else ""
            if part not in names:
                continue
            state = sh.get("state", "visible")
            rows: dict[int, dict[int, str]] = {}
            truncated = False
            for row in _xml(z, part).iter(S + "row"):
                ri = int(row.get("r", "0") or 0) - 1
                if ri >= MAX_ROWS:
                    truncated = True
                    break
                for c in row.findall(S + "c"):
                    ci = _col_index(c.get("r", "A1"))
                    if ci >= MAX_COLS:
                        continue
                    t = c.get("t")
                    v = c.find(S + "v")
                    if t == "s" and v is not None and v.text is not None and v.text.isdigit() and int(v.text) < len(shared):
                        val = shared[int(v.text)]
                    elif t == "inlineStr":
                        val = "".join(x.text or "" for x in c.iter(S + "t"))
                    elif v is not None and v.text is not None:
                        val = v.text
                        if t == "b":
                            val = "TRUE" if val == "1" else "FALSE"
                    else:
                        val = ""
                    if val != "":
                        rows.setdefault(ri, {})[ci] = val
            grid = []
            if rows:
                width = max(max(r) for r in rows.values()) + 1
                for ri in sorted(rows):
                    grid.append([rows[ri].get(ci, "") for ci in range(width)])
            title = f"## Sheet: {name}" + (" (hidden)" if state != "visible" else "")
            body = _md_table(grid) or "_(empty sheet)_"
            if truncated:
                body += f"\n\n_(truncated at {MAX_ROWS} rows)_"
            out.append(title + "\n\n" + body)
        if any(n.startswith("xl/charts/") for n in names):
            warnings.append("charts not extracted")
        if any(n.startswith("xl/media/") for n in names):
            warnings.append("embedded images not extracted")
    warnings.append("dates appear as Excel serial numbers and formulas as their last calculated value")
    return "\n\n".join(out)


# ---------------------------------------------------------------- pptx
def _pptx(path: str, warnings: list[str]) -> str:
    with _open_zip(path) as z:
        slides = sorted((n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)), key=lambda n: int(re.findall(r"\d+", n)[-1]))
        if not slides:
            raise ExtractError("no slides found – not a .pptx file")
        out = []
        for i, n in enumerate(slides, 1):
            paras = ["".join(t.text or "" for t in p.iter(A + "t")).strip() for p in _xml(z, n).iter(A + "p")]
            text = "\n".join(f"- {p}" for p in paras if p)
            notes = f"ppt/notesSlides/notesSlide{re.findall(r'[0-9]+', n)[-1]}.xml"
            if notes in z.namelist():
                np_ = ["".join(t.text or "" for t in p.iter(A + "t")).strip() for p in _xml(z, notes).iter(A + "p")]
                nt = " ".join(p for p in np_ if p and not p.isdigit())
                if nt:
                    text += f"\n\n_Notes:_ {nt}"
            out.append(f"## Slide {i}\n\n{text or '_(no text)_'}")
        if any(n.startswith("ppt/media/") for n in z.namelist()):
            warnings.append("embedded images not extracted")
    return "\n\n".join(out)


# ---------------------------------------------------------------- entry point
def extract(path: str, max_chars: int = 400_000) -> dict:
    """Return {source, type, markdown, chars, truncated, warnings}. Raises ExtractError for unsupported/unsafe input."""
    if not os.path.isfile(path):
        raise ExtractError(f"file not found: {path}")
    if os.path.getsize(path) > MAX_FILE_BYTES:
        raise ExtractError("file is larger than 50 MB")
    ext = os.path.splitext(path)[1].lower()
    warnings: list[str] = []
    if ext in (".doc", ".xls", ".ppt"):
        raise ExtractError(f"'{ext}' is a legacy binary format. Open it in Office and 'Save As' {ext}x (or export to PDF), then try again.")
    if ext == ".docx":
        text, kind = _docx(path, warnings), "docx"
    elif ext in (".xlsx", ".xlsm"):
        text, kind = _xlsx(path, warnings), "xlsx"
    elif ext == ".pptx":
        text, kind = _pptx(path, warnings), "pptx"
    elif ext in TEXT_EXT:
        with open(path, encoding="utf-8", errors="replace") as fh:
            raw = fh.read()
        if ext in (".csv", ".tsv"):
            rows = list(csv.reader(io.StringIO(raw), delimiter="\t" if ext == ".tsv" else ","))[:MAX_ROWS]
            raw = _md_table([r[:MAX_COLS] for r in rows])
        text, kind = raw, ext.lstrip(".")
    elif ext == ".pdf":
        raise ExtractError("PDF: attach or open it in your IDE chat (PDFs are supported natively there), or export the text to .txt / .docx first.")
    else:
        raise ExtractError(f"unsupported file type '{ext}'. Supported: .docx .xlsx .xlsm .pptx .csv .tsv .txt .md .json .yaml .xml .html")
    truncated = len(text) > max_chars
    if truncated:
        text = text[:max_chars]
        warnings.append(f"output truncated at {max_chars} characters")
    return {"source": os.path.basename(path), "type": kind, "chars": len(text), "truncated": truncated, "warnings": warnings, "markdown": text}
