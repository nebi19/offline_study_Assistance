"""File responses: Excel and CSV tables, question packs and sharing packs."""

from __future__ import annotations

import csv
import io
import json
from urllib.parse import quote

from fastapi import Response

from ..application.tables import Sheet
from ..infrastructure.xlsx import XLSX_TYPE, write_xlsx


def _headers(filename: str) -> dict[str, str]:
    plain = filename.encode("ascii", "ignore").decode().replace('"', "") or "download"
    return {"Content-Disposition": f"attachment; filename=\"{plain}\"; filename*=UTF-8''{quote(filename)}",
            "Cache-Control": "no-store"}


def excel(filename: str, sheets: list[Sheet]) -> Response:
    return Response(write_xlsx(sheets), media_type=XLSX_TYPE, headers=_headers(f"{filename}.xlsx"))


def json_file(filename: str, data: object) -> Response:
    return Response(json.dumps(data, ensure_ascii=False, indent=1).encode("utf-8"), media_type="application/json",
                    headers=_headers(f"{filename}.json"))


def pack_file(filename: str, data: bytes) -> Response:
    return Response(data, media_type="application/octet-stream", headers=_headers(filename))


def csv_file(filename: str, sheet: Sheet) -> Response:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(sheet.headers)
    for row in sheet.rows:  # text starting like a formula would run in Excel
        writer.writerow([f"'{v}" if isinstance(v, str) and v[:1] in "=+-@\t\r" else v for v in row])
    return Response(("\ufeff" + out.getvalue()).encode("utf-8"), media_type="text/csv; charset=utf-8",
                    headers=_headers(f"{filename}.csv"))
