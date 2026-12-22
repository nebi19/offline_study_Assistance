"""Tutoring groups: the tutor's own groups, the director's list of them, and joining with a code."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header, Response
from pydantic import BaseModel, Field

from ...application.school.students import IssuedCard
from ...application.school.tutoring import Member
from ...container import SchoolServices
from ...domain.school.entities import ClassSection, Staff
from ..dependencies import current_staff, services
from ..schemas import class_out
from .students import student_session_out

router = APIRouter(prefix="/api/school/tutoring-groups", tags=["tutoring groups"])
student_router = APIRouter(prefix="/api/student/groups", tags=["tutoring groups"])

NO_STORE = {"Cache-Control": "no-store"}


class GroupIn(BaseModel):
    title: str = Field(min_length=2, max_length=60)
    grade: str = Field(min_length=1, max_length=4)


class RenameIn(BaseModel):
    title: str = Field(min_length=2, max_length=60)


class GuestIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    guardian_phone: str = Field(default="", max_length=30)


def group_out(g: ClassSection, members: int | None = None) -> dict:
    out = {**class_out(g), "title": g.title, "join_code": g.join_code}
    if members is not None:
        out["members"] = members
    return out


def member_out(m: Member) -> dict:
    e = m.entry
    return {"student_id": e.student.id, "full_name": e.student.full_name, "roster_no": e.enrollment.roster_no,
            "guest": m.guest, "school_class": m.school_class, "login_id": e.student.login_id}


def card_out(c: IssuedCard) -> dict:
    return {"student_id": c.student.id, "full_name": c.student.full_name, "roster_no": c.roster_no,
            "login_id": c.login_id, "password": c.password}


# ------------------------------------------------------------------ tutor


@router.get("")
def my_groups(staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    school = s.academic.school()
    return {"allowed": school.tutoring_allowed, "own_students": school.tutoring_own_students,
            "groups": [group_out(g, s.tutoring.size(g)) for g in s.tutoring.my_groups(staff)]}


@router.post("", status_code=201)
def create_group(body: GroupIn, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return group_out(s.tutoring.create(staff, body.title, body.grade), 0)


@router.get("/all")
def all_groups(staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    """For the director: every group, its tutor and size. Not its members or work."""
    return {"groups": [{"id": g.group.id, "title": g.group.title, "grade": g.group.grade, "tutor": g.tutor,
                        "members": g.members, "guests": g.guests} for g in s.tutoring.all_groups(staff)]}


@router.get("/{group_id}")
def group_detail(group_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    group, members = s.tutoring.members(staff, group_id)
    return {"group": group_out(group, len(members)), "members": [member_out(m) for m in members]}


@router.put("/{group_id}")
def rename_group(group_id: str, body: RenameIn, staff: Staff = Depends(current_staff),
                 s: SchoolServices = Depends(services)) -> dict:
    return group_out(s.tutoring.rename(staff, group_id, body.title))


@router.post("/{group_id}/code")
def new_code(group_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return group_out(s.tutoring.new_code(staff, group_id))


@router.delete("/{group_id}", status_code=204)
def delete_group(group_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> Response:
    s.tutoring.delete(staff, group_id)
    return Response(status_code=204)


@router.post("/{group_id}/guests", status_code=201)
def add_guest(group_id: str, body: GuestIn, response: Response, staff: Staff = Depends(current_staff),
              s: SchoolServices = Depends(services)) -> dict:
    """A learner from outside the school. The temporary password is shown only in this response."""
    response.headers.update(NO_STORE)
    return card_out(s.tutoring.add_guest(staff, group_id, body.full_name, body.guardian_phone))


@router.post("/{group_id}/members/{student_id}/password")
def new_guest_password(group_id: str, student_id: str, response: Response, staff: Staff = Depends(current_staff),
                       s: SchoolServices = Depends(services)) -> dict:
    response.headers.update(NO_STORE)
    return card_out(s.tutoring.new_guest_password(staff, group_id, student_id))


@router.delete("/{group_id}/members/{student_id}", status_code=204)
def remove_member(group_id: str, student_id: str, staff: Staff = Depends(current_staff),
                  s: SchoolServices = Depends(services)) -> Response:
    s.tutoring.remove_member(staff, group_id, student_id)
    return Response(status_code=204)


# ---------------------------------------------------------------- student


@student_router.get("/{code}")
def find_group(code: str, s: SchoolServices = Depends(services)) -> dict:
    group, tutor = s.tutoring.find(code)
    return {"group": {"id": group.id, "label": group.label, "grade": group.grade, "group": True}, "tutor": tutor}


@student_router.post("/{code}/join")
def join_group(code: str, response: Response, x_student_token: str = Header(default=""),
               s: SchoolServices = Depends(services)) -> dict:
    """A signed-in student joins; the answer carries a new session in the group."""
    response.headers.update(NO_STORE)
    token, student, group = s.tutoring.join(x_student_token.strip(), code)
    return {"token": token, **student_session_out(s, student, group)}
