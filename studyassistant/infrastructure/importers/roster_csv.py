"""Read a class list exported from Excel (CSV) into roster rows.

Accepts what Excel produces in practice: a UTF-8 byte-order mark, comma or
semicolon separators, extra blank lines, and English or Amharic headers.
"""

from __future__ import annotations

import csv
import io

from ...application.school.students import RosterRow
from ...domain.errors import ValidationFailed

MAX_BYTES = 2 * 1024 * 1024

# Accepted header names (lower case, spaces removed) for each column.
HEADERS = {
    "roster_no": {"roster_no", "rosterno", "roster", "no", "number", "ተ.ቁ", "ተራቁጥር", "ቁጥር"},
    "full_name": {"full_name", "fullname", "name", "studentname", "ሙሉስም", "ስም"},
    "sex": {"sex", "gender", "ጾታ", "ፆታ"},
    "class_label": {"class", "section", "grade_section", "ክፍል"},
    "guardian_name": {"guardian_name", "guardian", "parent", "parentname", "የወላጅስም", "ወላጅ"},
    "guardian_phone": {"guardian_phone", "phone", "parentphone", "phonenumber", "ስልክ", "የወላጅስልክ"},
}

TEMPLATE = "roster_no,full_name,sex,class,guardian_name,guardian_phone\n1,Abebe Kebede,M,8B,Kebede Alemu,0911234567\n"


def parse_roster_csv(data: bytes) -> list[RosterRow]:
    if len(data) > MAX_BYTES:
        raise ValidationFailed("The file is too large (2 MB at most)")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValidationFailed("Save the file as 'CSV UTF-8' in Excel and upload it again") from None
    lines = text.splitlines()
    if not any(line.strip() for line in lines):
        raise ValidationFailed("The file is empty")
    delimiter = ";" if lines[0].count(";") > lines[0].count(",") else ","
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    header = next(reader)
    columns: dict[str, int] = {}
    for index, name in enumerate(header):
        key = "".join(name.split()).lower()
        for field, names in HEADERS.items():
            if key in names and field not in columns:
                columns[field] = index
    missing = [f for f in ("roster_no", "full_name") if f not in columns]
    if missing:
        raise ValidationFailed(
            "The first row must name the columns, e.g. roster_no, full_name, sex, class, guardian_name, guardian_phone",
            missing=missing,
        )
    rows = []
    for line_no, cells in enumerate(reader, start=2):
        if not any(c.strip() for c in cells):
            continue

        def cell(field: str) -> str:
            i = columns.get(field)
            return cells[i].strip() if i is not None and i < len(cells) else ""

        rows.append(RosterRow(line_no, cell("roster_no"), cell("full_name"), cell("sex"), cell("class_label"),
                              cell("guardian_name"), cell("guardian_phone")))
    return rows
