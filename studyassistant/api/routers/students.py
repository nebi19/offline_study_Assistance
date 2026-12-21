"""Students: roster import, class lists, PIN cards (staff) and sign-in (students)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header, Query, Request, Response

from ...container import SchoolServices
from ...domain.errors import ValidationFailed
from ...domain.school.entities import Staff
from ...infrastructure.importers.roster_csv import MAX_BYTES, TEMPLATE, parse_roster_csv
from ...infrastructure.network import lan_addresses
from ...infrastructure.qr import qr_matrix
from ..dependencies import current_staff, services
from ..schemas import (
    IssuePinsIn,
    StudentLoginIn,
    StudentUpdateIn,
    TransferIn,
    class_out,
    enrolled_out,
    import_report_out,
    student_out,
)

staff_router = APIRouter(prefix="/api/school", tags=["students"])
student_router = APIRouter(prefix="/api/student", tags=["student sign-in"])

NO_STORE = {"Cache-Control": "no-store"}


# ---------------------------------------------------------------- staff side


@staff_router.get("/students/template.csv")
def roster_template() -> Response:
    return Response(TEMPLATE, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="class-list-template.csv"'})


@staff_router.post("/students/import")
async def import_roster(
    request: Request,
    class_id: str | None = Query(default=None),
    commit: bool = Query(default=False),
    staff: Staff = Depends(current_staff),
    s: SchoolServices = Depends(services),
) -> dict:
    """Send the CSV file as the request body. Without ``commit`` nothing is saved (preview)."""
    data = await request.body()
    if len(data) > MAX_BYTES:
        raise ValidationFailed("The file is too large (2 MB at most)")
    rows = parse_roster_csv(data)
    return import_report_out(s.students.import_roster(staff, rows, class_id=class_id, commit=commit))


@staff_router.get("/classes/{class_id}/students")
def class_list(class_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    section, students = s.students.class_list(staff, class_id)
    return {"class": class_out(section), "students": [enrolled_out(e) for e in students]}


@staff_router.patch("/students/{student_id}")
def update_student(student_id: str, body: StudentUpdateIn, staff: Staff = Depends(current_staff),
                   s: SchoolServices = Depends(services)) -> dict:
    return student_out(s.students.update(staff, student_id, body.model_dump(exclude_none=True)))


@staff_router.post("/students/{student_id}/transfer")
def transfer_student(student_id: str, body: TransferIn, staff: Staff = Depends(current_staff),
                     s: SchoolServices = Depends(services)) -> dict:
    moved = s.students.transfer(staff, student_id, body.class_id)
    return {"class_id": moved.class_section_id, "roster_no": moved.roster_no}


@staff_router.post("/students/{student_id}/withdraw", status_code=204)
def withdraw_student(student_id: str, staff: Staff = Depends(current_staff),
                     s: SchoolServices = Depends(services)) -> Response:
    s.students.withdraw(staff, student_id)
    return Response(status_code=204)


@staff_router.get("/addresses")
def addresses(request: Request, _: Staff = Depends(current_staff)) -> dict:
    """Where other devices in the lab find the app (for the QR codes on sign-in cards)."""
    port = request.url.port
    return {"addresses": [f"http://{ip}{f':{port}' if port and port != 80 else ''}" for ip in lan_addresses()]}


@staff_router.post("/classes/{class_id}/pins")
def issue_pins(class_id: str, response: Response, body: IssuePinsIn | None = None,
               staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    """New PINs for printing. They are shown only in this response."""
    response.headers.update(NO_STORE)
    issued = s.students.issue_pins(staff, class_id, body.student_ids if body else None)
    section = s.academic.class_section(class_id)
    return {"class": class_out(section),
            "cards": [{"student_id": c.student.id, "full_name": c.student.full_name, "roster_no": c.roster_no,
                       "pin": c.pin,
                       # The part after "#" stays in the browser; it is never sent to a server.
                       "qr": qr_matrix(f"{body.address}/#card={section.id}.{c.student.id}.{c.pin}") if body and body.address else None}
                      for c in issued]}


# -------------------------------------------------------------- student side


def student_token(x_student_token: str = Header(default="")) -> str:
    return x_student_token.strip()


@student_router.get("/classes")
def current_classes(s: SchoolServices = Depends(services)) -> dict:
    if not s.setup.is_configured():
        return {"student_mode": "anonymous", "classes": []}
    mode = str(s.academic.school().student_mode)
    return {"student_mode": mode, "classes": [class_out(c) for c in s.student_auth.current_classes()]}


@student_router.get("/classes/{class_id}/roster")
def sign_in_roster(class_id: str, s: SchoolServices = Depends(services)) -> dict:
    section, students = s.student_auth.sign_in_roster(class_id)
    # Only what a child needs to find their own name.
    return {"class": class_out(section),
            "students": [{"id": e.student.id, "roster_no": e.enrollment.roster_no, "full_name": e.student.full_name}
                         for e in students]}


@student_router.post("/login")
def student_login(body: StudentLoginIn, response: Response, s: SchoolServices = Depends(services)) -> dict:
    response.headers.update(NO_STORE)
    token, student, section = s.student_auth.login(body.class_id, body.student_id, body.pin)
    return {"token": token, "student": {"id": student.id, "full_name": student.full_name},
            "class": class_out(section)}


@student_router.post("/logout", status_code=204)
def student_logout(token: str = Depends(student_token), s: SchoolServices = Depends(services)) -> Response:
    if token:
        s.student_auth.logout(token)
    return Response(status_code=204)


@student_router.get("/me")
def student_me(token: str = Depends(student_token), s: SchoolServices = Depends(services)) -> dict:
    student, section = s.student_auth.authenticate(token)
    return {"student": {"id": student.id, "full_name": student.full_name}, "class": class_out(section)}
