"""Students: roster import, class lists, sign-in cards (staff) and sign-in (students)."""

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
    IssueCardsIn,
    StudentLoginIn,
    StudentPasswordIn,
    SwitchClassIn,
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


@staff_router.post("/classes/{class_id}/cards")
def issue_cards(class_id: str, response: Response, body: IssueCardsIn | None = None,
                staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    """Sign-in cards: student IDs and new temporary passwords, shown only in this response."""
    response.headers.update(NO_STORE)
    issued = s.students.issue_cards(staff, class_id, body.student_ids if body else None)
    section = s.academic.class_section(class_id)
    return {"class": class_out(section),
            "cards": [{"student_id": c.student.id, "full_name": c.student.full_name, "roster_no": c.roster_no,
                       "login_id": c.login_id, "password": c.password,
                       # The part after "#" stays in the browser; it is never sent to a server.
                       "qr": qr_matrix(f"{body.address}/#card={c.login_id}.{c.password}") if body and body.address else None}
                      for c in issued]}


# -------------------------------------------------------------- student side


def student_token(x_student_token: str = Header(default="")) -> str:
    return x_student_token.strip()


@student_router.get("/classes")
def current_classes(s: SchoolServices = Depends(services)) -> dict:
    if not s.setup.is_configured():
        return {"student_mode": "anonymous", "classes": [], "tutoring": False}
    school = s.academic.school()
    return {"student_mode": str(school.student_mode), "tutoring": school.tutoring_allowed,
            "classes": [class_out(c) for c in s.student_auth.current_classes()]}


@student_router.post("/login")
def student_login(body: StudentLoginIn, response: Response, s: SchoolServices = Depends(services)) -> dict:
    response.headers.update(NO_STORE)
    token, student, section = s.student_auth.login(body.login_id, body.password)
    return {"token": token, **student_session_out(s, student, section)}


@student_router.post("/password", status_code=204)
def student_password(body: StudentPasswordIn, token: str = Depends(student_token),
                     s: SchoolServices = Depends(services)) -> Response:
    s.student_auth.change_password(token, body.current_password, body.new_password)
    return Response(status_code=204)


@student_router.post("/switch")
def switch_class(body: SwitchClassIn, response: Response, token: str = Depends(student_token),
                 s: SchoolServices = Depends(services)) -> dict:
    """Learn in another of the student's classes or groups: a new session there."""
    response.headers.update(NO_STORE)
    new_token, student, section = s.student_auth.switch_class(token, body.class_id)
    return {"token": new_token, **student_session_out(s, student, section)}


@student_router.post("/logout", status_code=204)
def student_logout(token: str = Depends(student_token), s: SchoolServices = Depends(services)) -> Response:
    if token:
        s.student_auth.logout(token)
    return Response(status_code=204)


@student_router.get("/me")
def student_me(token: str = Depends(student_token), s: SchoolServices = Depends(services)) -> dict:
    student, section = s.student_auth.authenticate(token)
    return student_session_out(s, student, section)


def student_session_out(s: SchoolServices, student, section) -> dict:
    return {"student": {"id": student.id, "full_name": student.full_name, "login_id": student.login_id},
            "class": class_out(section),
            "classes": [class_out(c) for c in s.student_auth.classes_of(student.id)],
            "must_change_password": s.student_auth.must_change_password(student.id)}
