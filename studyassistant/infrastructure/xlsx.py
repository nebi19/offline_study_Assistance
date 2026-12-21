"""Small Excel (.xlsx) reader and writer, standard library only.

The app is installed on computers without internet, so every extra package has
a cost. Schools only need plain tables: text and numbers, one header row.
Text is always written as text, so a name starting with "=" is never a formula.
"""

from __future__ import annotations

import io
import re
import zipfile
from xml.etree import ElementTree
from xml.sax.saxutils import escape

from ..application.tables import Sheet
from ..domain.errors import ValidationFailed

XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PKG = "http://schemas.openxmlformats.org/package/2006"
_HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
_ILLEGAL = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")
MAX_UNPACKED = 20 * 1024 * 1024
MAX_ROWS = 5000
MAX_COLUMNS = 200


# ----------------------------------------------------------------- writing


def write_xlsx(sheets: list[Sheet]) -> bytes:
    names = _sheet_names(sheets)
    parts = {
        "[Content_Types].xml": _HEAD + f'<Types xmlns="{_PKG}/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            + "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                      for i in range(1, len(sheets) + 1)) + "</Types>",
        "_rels/.rels": _HEAD + f'<Relationships xmlns="{_PKG}/relationships"><Relationship Id="rId1" Type="{_REL}/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        "xl/workbook.xml": _HEAD + f'<workbook xmlns="{_MAIN}" xmlns:r="{_REL}"><sheets>'
            + "".join(f'<sheet name="{escape(n, {chr(34): "&quot;"})}" sheetId="{i}" r:id="rId{i}"/>' for i, n in enumerate(names, 1))
            + "</sheets></workbook>",
        "xl/_rels/workbook.xml.rels": _HEAD + f'<Relationships xmlns="{_PKG}/relationships">'
            + "".join(f'<Relationship Id="rId{i}" Type="{_REL}/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1))
            + f'<Relationship Id="rId{len(sheets) + 1}" Type="{_REL}/styles" Target="styles.xml"/></Relationships>',
        "xl/styles.xml": _HEAD + f'<styleSheet xmlns="{_MAIN}"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font>'
            '<font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
            '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>'
            '<borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs>'
            '<cellXfs count="2"><xf xfId="0"/><xf xfId="0" fontId="1" applyFont="1"/></cellXfs></styleSheet>',
    }
    for i, sheet in enumerate(sheets, 1):
        parts[f"xl/worksheets/sheet{i}.xml"] = _sheet_xml(sheet)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in parts.items():
            z.writestr(name, text.encode("utf-8"))
    return out.getvalue()


def _sheet_names(sheets: list[Sheet]) -> list[str]:
    names: list[str] = []
    for i, s in enumerate(sheets, 1):  # Excel: at most 31 characters, unique, some symbols not allowed
        base = re.sub(r"[\[\]:*?/\\]", " ", s.name).strip(" '")[:31] or f"Sheet{i}"
        name, n = base, 2
        while name.lower() in (x.lower() for x in names):
            name, n = f"{base[:27]} {n}", n + 1
        names.append(name)
    return names


def _sheet_xml(sheet: Sheet) -> str:
    rows = [sheet.headers, *sheet.rows]
    widths = [min(45, max(6, *(len(str(r[c])) for r in rows if c < len(r) and r[c] is not None), 6) + 2)
              for c in range(len(sheet.headers))]
    cols = "".join(f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>' for i, w in enumerate(widths, 1))
    body = "".join(f'<row r="{n}">' + "".join(_cell(column_name(c) + str(n), v, bold=n == 1) for c, v in enumerate(row)) + "</row>"
                   for n, row in enumerate(rows, 1))
    return (_HEAD + f'<worksheet xmlns="{_MAIN}"><sheetViews><sheetView workbookViewId="0">'
            '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
            + (f"<cols>{cols}</cols>" if cols else "") + f"<sheetData>{body}</sheetData></worksheet>")


def _cell(ref: str, value: object, bold: bool) -> str:
    style = ' s="1"' if bold else ""
    if value is None or value == "":
        return ""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f'<c r="{ref}"{style}><v>{value}</v></c>'
    text = escape(_ILLEGAL.sub("", str(value)))
    return f'<c r="{ref}"{style} t="inlineStr"><is><t xml:space="preserve">{text}</t></is></c>'


def column_name(index: int) -> str:
    name = ""
    index += 1
    while index:
        index, rest = divmod(index - 1, 26)
        name = chr(65 + rest) + name
    return name


# ----------------------------------------------------------------- reading


def read_xlsx(data: bytes) -> list[list[str]]:
    """The first sheet as rows of text (numbers as Excel stores them, whole numbers without ".0")."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if sum(i.file_size for i in z.infolist()) > MAX_UNPACKED:
                raise ValidationFailed("The Excel file is too large")
            shared = []
            if "xl/sharedStrings.xml" in z.namelist():
                shared = [_text(si) for si in _parse(z.read("xl/sharedStrings.xml"))]
            return _rows(_parse(z.read(_first_sheet(z))), shared)
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError, IndexError, ValueError) as exc:
        raise ValidationFailed("This is not an Excel file (.xlsx) the app can read") from exc


def _parse(raw: bytes) -> ElementTree.Element:
    if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:  # never in real Excel files; blocks entity bombs
        raise ValidationFailed("This is not an Excel file (.xlsx) the app can read")
    return ElementTree.fromstring(raw)


def _first_sheet(z: zipfile.ZipFile) -> str:
    book = _parse(z.read("xl/workbook.xml"))
    rel_id = book.find(f"{{{_MAIN}}}sheets")[0].get(f"{{{_REL}}}id")  # type: ignore[index]
    for rel in _parse(z.read("xl/_rels/workbook.xml.rels")):
        if rel.get("Id") == rel_id:
            target = rel.get("Target", "")
            return target.lstrip("/") if target.startswith("/") else f"xl/{target}"
    raise KeyError("sheet")


def _text(node: ElementTree.Element) -> str:
    """Text of a string item: plain or rich-text runs, without phonetic hints."""
    out = []
    for child in node:
        if child.tag == f"{{{_MAIN}}}t":
            out.append(child.text or "")
        elif child.tag == f"{{{_MAIN}}}r":
            out.extend(t.text or "" for t in child.iter(f"{{{_MAIN}}}t"))
    return "".join(out)


def _rows(sheet: ElementTree.Element, shared: list[str]) -> list[list[str]]:
    rows: list[list[str]] = []
    for row in sheet.iter(f"{{{_MAIN}}}row"):
        number = int(row.get("r") or len(rows) + 1)
        if number > MAX_ROWS:
            raise ValidationFailed(f"The sheet has more than {MAX_ROWS} rows")
        while len(rows) < number:
            rows.append([])
        cells = rows[number - 1]
        for cell in row.iter(f"{{{_MAIN}}}c"):
            col = _column_index(cell.get("r") or "") if cell.get("r") else len(cells)
            if col >= MAX_COLUMNS:
                continue
            while len(cells) <= col:
                cells.append("")
            cells[col] = _value(cell, shared)
    return rows


def _column_index(ref: str) -> int:
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group():  # type: ignore[union-attr]
        n = n * 26 + ord(ch) - 64
    return n - 1


def _value(cell: ElementTree.Element, shared: list[str]) -> str:
    kind = cell.get("t", "n")
    if kind == "inlineStr":
        node = cell.find(f"{{{_MAIN}}}is")
        return _text(node).strip() if node is not None else ""
    node = cell.find(f"{{{_MAIN}}}v")
    raw = (node.text or "") if node is not None else ""
    if kind == "s" and raw:
        return shared[int(raw)].strip()
    if kind == "n" and raw:
        number = float(raw)
        return str(int(number)) if number.is_integer() else repr(round(number, 10))
    return raw.strip()
