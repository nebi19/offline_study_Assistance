"""The mastery grid of a class: students against units."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ...application.school.peer_groups import GroupMember
from ...application.school.students import Learner
from ...container import SchoolServices
from ...domain.school.entities import Staff
from ...domain.school.mastery import Evidence
from ..dependencies import current_learner, current_staff, services
from ..schemas import class_out

router = APIRouter(prefix="/api/school", tags=["mastery"])


def cell_out(e: Evidence) -> dict:
    return {"level": e.level, "right": e.right, "answered": e.answered,
            "quiz": [e.quiz_right, e.quiz_total], "exercises": [e.exercises_right, e.exercises_tried],
            "contests": [e.contest_right, e.contest_answered], "read": [e.sections_read, e.sections]}


@router.get("/classes/{class_id}/mastery")
def mastery_grid(class_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    g = s.mastery.grid(staff, class_id)
    return {
        "class": class_out(g.section),
        "units": [{"id": u.id, "number": u.number, "title": u.title, "counts": g.unit_counts(i)}
                  for i, u in enumerate(g.units)],
        "students": [{"id": r.enrolled.student.id, "roster_no": r.enrolled.enrollment.roster_no,
                      "full_name": r.enrolled.student.full_name, "cells": [cell_out(c) for c in r.cells]}
                     for r in g.rows],
    }


# ------------------------------------------------------------ 1-to-5 groups

student_router = APIRouter(prefix="/api/student", tags=["mastery"])


class MakeGroupsIn(BaseModel):
    size: int = Field(default=6, ge=3, le=8)


class MoveIn(BaseModel):
    student_id: str
    group_id: str


class LeaderIn(BaseModel):
    student_id: str


def member_out(m: GroupMember, with_units: bool = True) -> dict:
    out = {"id": m.enrolled.student.id, "roster_no": m.enrolled.enrollment.roster_no, "full_name": m.enrolled.student.full_name}
    if with_units:
        out.update(mastered=m.mastered, struggling=[{"id": u.id, "number": u.number, "title": u.title} for u in m.struggling])
    return out


@router.get("/classes/{class_id}/peer-groups")
def peer_groups(class_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    section, groups, unplaced = s.peer_groups.groups(staff, class_id)
    return {"class": class_out(section),
            "groups": [{"id": g.group.id, "number": g.group.number,
                        "leader": member_out(g.leader) if g.leader else None,
                        "members": [member_out(m) for m in g.members]} for g in groups],
            "unplaced": [member_out(m) for m in unplaced]}


@router.post("/classes/{class_id}/peer-groups")
def make_peer_groups(class_id: str, body: MakeGroupsIn, staff: Staff = Depends(current_staff),
                     s: SchoolServices = Depends(services)) -> dict:
    s.peer_groups.make(staff, class_id, body.size)
    return peer_groups(class_id, staff, s)


@router.delete("/classes/{class_id}/peer-groups", status_code=204)
def clear_peer_groups(class_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> None:
    s.peer_groups.clear(staff, class_id)


@router.post("/classes/{class_id}/peer-groups/move")
def move_student(class_id: str, body: MoveIn, staff: Staff = Depends(current_staff),
                 s: SchoolServices = Depends(services)) -> dict:
    s.peer_groups.move(staff, class_id, body.student_id, body.group_id)
    return peer_groups(class_id, staff, s)


@router.put("/classes/{class_id}/peer-groups/{group_id}/leader")
def set_leader(class_id: str, group_id: str, body: LeaderIn, staff: Staff = Depends(current_staff),
               s: SchoolServices = Depends(services)) -> dict:
    s.peer_groups.set_leader(staff, class_id, group_id, body.student_id)
    return peer_groups(class_id, staff, s)


@student_router.get("/peer-group")
def my_peer_group(learner: Learner | None = Depends(current_learner), s: SchoolServices = Depends(services)) -> dict:
    g = s.peer_groups.mine(learner)
    if g is None:
        return {"group": None}
    return {"group": {"number": g.number, "leader": g.leader_name, "is_leader": g.is_leader,
                      "members": [{**member_out(m, with_units=g.is_leader), "leader": m.enrolled.student.id == g.leader_id}
                                  for m in g.members]}}
