"""Keeping it running: health, backups, restore; and data export and deletion."""

from __future__ import annotations

import tempfile
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, Depends, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from pydantic import BaseModel

from ...container import SchoolServices
from ...domain.errors import ValidationFailed
from ...domain.school.entities import Staff
from ...domain.school.insights import Period
from ..dependencies import current_staff, services, setup_allowed, setup_done
from ..downloads import csv_file, excel
from .insights import period

router = APIRouter(prefix="/api/system", tags=["system"])
data_router = APIRouter(prefix="/api/school", tags=["data"])
MAX_BACKUP = 2 * 1024**3


class UsbIn(BaseModel):
    drive: str


@router.get("/health")
def health(request: Request, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    items = s.system.health(staff, request.app.state.probes)
    return {"items": [vars(i) for i in items]}


@router.get("/backups")
def backups(staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    files, drives, copied = s.system.backups(staff)
    return {"backups": [vars(b) for b in files], "drives": [vars(d) for d in drives], "last_usb_copy": copied}


@router.post("/backups", status_code=201)
def backup_now(staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return vars(s.system.backup_now(staff))


@router.get("/backups/{name}/download")
def download(name: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> FileResponse:
    return FileResponse(s.system.backup_path(staff, name), filename=name, media_type="application/octet-stream",
                        headers={"Cache-Control": "no-store"})


@router.post("/backups/{name}/usb")
def copy_to_usb(name: str, body: UsbIn, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return {"saved_as": s.system.copy_to_usb(staff, name, body.drive)}


@router.post("/backups/{name}/restore")
def restore(name: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return {"school": s.system.restore(staff, name)}


@asynccontextmanager
async def _uploaded(request: Request) -> AsyncIterator[Path]:
    """The request body as a private temporary file, removed afterwards."""
    with tempfile.TemporaryDirectory() as folder:
        path, size = Path(folder) / "uploaded.db", 0
        with open(path, "wb") as out:
            async for part in request.stream():
                size += len(part)
                if size > MAX_BACKUP:
                    raise ValidationFailed("The file is too large to be a backup")
                out.write(part)
        yield path


@router.post("/restore-file")
async def restore_file(request: Request, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    async with _uploaded(request) as path:
        return {"school": await run_in_threadpool(s.system.restore_file, staff, path)}


@router.post("/restore-first", dependencies=[Depends(setup_allowed)])
async def restore_on_new_computer(request: Request, s: SchoolServices = Depends(services)) -> dict:
    """Instead of setup: bring a school back on a new computer. Same rule as setup for who may."""
    async with _uploaded(request) as path:
        school = await run_in_threadpool(s.system.restore_on_new_computer, path)
    setup_done(request)
    return {"school": school}


# ------------------------------------------------------------ data of the school


@data_router.get("/exports/students.xlsx")
def export_students(class_id: str | None = None, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> Response:
    year = s.academic.current_year()
    classes = [s.academic.class_section(class_id)] if class_id else (s.academic.my_classes(staff, year.id) if year else [])
    if not classes:
        raise ValidationFailed("There are no classes to export")
    lists = [(c.label, s.students.class_list(staff, c.id)[1]) for c in classes]
    return excel(f"Students {classes[0].label if class_id else 'all classes'}", s.system.students_sheets(staff, lists))


@data_router.get("/exports/usage.csv")
def export_usage(when: Period = Depends(period), staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> Response:
    """Anonymous counts for funders or the education office."""
    return csv_file("anonymous usage", s.system.anonymous_usage(staff, when))


@data_router.get("/students/former")
def former_students(staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return {"students": [{"id": x.id, "full_name": x.full_name} for x in s.system.former_students(staff)]}


@data_router.delete("/students/{student_id}", status_code=204)
def delete_student(student_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> Response:
    s.system.delete_student(staff, student_id)
    return Response(status_code=204)
