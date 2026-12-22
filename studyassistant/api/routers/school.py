"""School administration: profile, academic years, subjects, classes, staff, audit."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from ...application.school.academic import TermInput, ec_date
from ...container import SchoolServices
from ...domain.errors import NotFound
from ...domain.school.entities import Staff
from ...domain.school.roles import Permission
from ..dependencies import current_staff, requires, services
from ..schemas import (
    AcademicYearIn,
    ActiveIn,
    ClassSectionIn,
    HomeroomIn,
    PasswordResetIn,
    RolesIn,
    SchoolUpdateIn,
    StaffIn,
    SubjectIn,
    TeachingAssignmentIn,
    assignment_out,
    audit_out,
    class_out,
    school_out,
    staff_out,
    subject_out,
    year_out,
)

router = APIRouter(prefix="/api/school", tags=["school"])

MANAGE = Depends(requires(Permission.SCHOOL_MANAGE))
STAFF = Depends(requires(Permission.STAFF_MANAGE))


# -------------------------------------------------------------------- school


@router.get("")
def get_school(_: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return school_out(s.academic.school())


@router.patch("")
def update_school(body: SchoolUpdateIn, staff: Staff = MANAGE, s: SchoolServices = Depends(services)) -> dict:
    changes = body.model_dump(exclude_none=True, exclude={"guardian_consent_confirmed"})
    return school_out(s.academic.update_school(staff, changes, guardian_consent_confirmed=body.guardian_consent_confirmed))


# --------------------------------------------------------------------- years


@router.get("/years")
def list_years(_: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return {"years": [year_out(y) for y in s.academic.years()]}


@router.post("/years", status_code=201)
def create_year(body: AcademicYearIn, staff: Staff = MANAGE, s: SchoolServices = Depends(services)) -> dict:
    terms = [TermInput(t.name, ec_date(t.starts_on), ec_date(t.ends_on)) for t in body.terms]
    year = s.academic.create_year(
        staff, body.ec_year, ec_date(body.starts_on), ec_date(body.ends_on), terms, body.make_current
    )
    return year_out(year)


@router.post("/years/{year_id}/current")
def set_current_year(year_id: str, staff: Staff = MANAGE, s: SchoolServices = Depends(services)) -> dict:
    return year_out(s.academic.set_current_year(staff, year_id))


# ------------------------------------------------------------------ subjects


@router.get("/subjects")
def list_subjects(_: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return {"subjects": [subject_out(x) for x in s.academic.subjects()]}


@router.post("/subjects", status_code=201)
def create_subject(body: SubjectIn, staff: Staff = MANAGE, s: SchoolServices = Depends(services)) -> dict:
    return subject_out(s.academic.create_subject(staff, body.code, body.name_en, body.name_am, tuple(body.book_ids)))


# ------------------------------------------------------------------- classes


@router.get("/classes")
def list_classes(
    year_id: str | None = None,
    mine: bool = False,
    groups: bool = False,
    staff: Staff = Depends(current_staff),
    s: SchoolServices = Depends(services),
) -> dict:
    if year_id is None:
        current = s.academic.current_year()
        if current is None:
            raise NotFound("No current academic year. Create one first.")
        year_id = current.id
    classes = s.academic.my_classes(staff, year_id) if mine else s.academic.classes(year_id)
    if mine and groups:  # the teacher's own tutoring groups after their school classes
        classes += [g for g in s.tutoring.my_groups(staff) if g.academic_year_id == year_id]
    return {"academic_year_id": year_id, "classes": [class_out(c) for c in classes]}


@router.post("/classes", status_code=201)
def create_class(body: ClassSectionIn, staff: Staff = MANAGE, s: SchoolServices = Depends(services)) -> dict:
    section = s.academic.create_class(staff, body.academic_year_id, body.grade, body.name, body.homeroom_staff_id)
    return class_out(section)


@router.put("/classes/{class_id}/homeroom")
def set_homeroom(class_id: str, body: HomeroomIn, staff: Staff = MANAGE, s: SchoolServices = Depends(services)) -> dict:
    return class_out(s.academic.set_homeroom(staff, class_id, body.staff_id))


# --------------------------------------------------------------------- staff


@router.get("/staff")
def list_staff(staff: Staff = STAFF, s: SchoolServices = Depends(services)) -> dict:
    return {"staff": [staff_out(x) for x in s.staff.list(staff)]}


@router.post("/staff", status_code=201)
def create_staff(body: StaffIn, staff: Staff = STAFF, s: SchoolServices = Depends(services)) -> dict:
    return staff_out(s.staff.create(staff, body.full_name, body.username, body.password, body.roles))


@router.put("/staff/{staff_id}/roles")
def set_roles(staff_id: str, body: RolesIn, staff: Staff = STAFF, s: SchoolServices = Depends(services)) -> dict:
    return staff_out(s.staff.set_roles(staff, staff_id, body.roles))


@router.post("/staff/{staff_id}/password", status_code=204)
def reset_password(staff_id: str, body: PasswordResetIn, staff: Staff = STAFF, s: SchoolServices = Depends(services)) -> None:
    s.staff.reset_password(staff, staff_id, body.new_password)


@router.put("/staff/{staff_id}/active")
def set_active(staff_id: str, body: ActiveIn, staff: Staff = STAFF, s: SchoolServices = Depends(services)) -> dict:
    return staff_out(s.staff.set_active(staff, staff_id, body.active))


# ------------------------------------------------------ teaching assignments


@router.get("/teaching")
def list_teaching(
    staff_id: str | None = None,
    class_section_id: str | None = None,
    staff: Staff = Depends(current_staff),
    s: SchoolServices = Depends(services),
) -> dict:
    found = s.staff.assignments(staff, staff_id=staff_id, class_section_id=class_section_id)
    return {"assignments": [assignment_out(a) for a in found]}


@router.post("/teaching", status_code=201)
def assign(body: TeachingAssignmentIn, staff: Staff = STAFF, s: SchoolServices = Depends(services)) -> dict:
    return assignment_out(s.staff.assign(staff, body.staff_id, body.class_section_id, body.subject_id))


@router.delete("/teaching/{assignment_id}", status_code=204)
def unassign(assignment_id: str, staff: Staff = STAFF, s: SchoolServices = Depends(services)) -> None:
    s.staff.unassign(staff, assignment_id)


# --------------------------------------------------------------------- audit


@router.get("/audit")
def audit(
    limit: int = Query(default=100, ge=1, le=500),
    before_id: int | None = None,
    staff: Staff = Depends(requires(Permission.AUDIT_VIEW)),
    s: SchoolServices = Depends(services),
) -> dict:
    return {"entries": [audit_out(e) for e in s.audit.recent(staff, limit, before_id)]}
