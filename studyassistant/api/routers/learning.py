"""Per-class learning: units a class sees, assignments, progress (staff and students)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response

from ...application.school.academic import ec_date as parse_ec_date
from ...application.school.learning import AssignmentInput
from ...application.school.students import Learner
from ...container import SchoolServices
from ...domain.errors import NotFound
from ...domain.school.entities import Staff
from ...domain.school.learning import Exercise
from ..dependencies import current_learner, current_staff, services
from ..schemas import (
    AssignmentCopyIn,
    AssignmentEditIn,
    AssignmentIn,
    UnitVisibilityIn,
    class_out,
    class_unit_out,
    enrolled_out,
    status_out,
    unit_brief,
    work_assignment_out,
    work_out,
)

staff_router = APIRouter(prefix="/api/school", tags=["class learning"])
student_router = APIRouter(prefix="/api/student", tags=["student learning"])


def _day(value: str | None):
    return parse_ec_date(value) if value else None


# ---------------------------------------------------------------- staff side


@staff_router.get("/classes/{class_id}/units")
def class_units(class_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    section, units = s.learning.class_units(staff, class_id)
    return {"class": class_out(section), "units": [class_unit_out(u) for u in units]}


@staff_router.put("/classes/{class_id}/units/{unit_id}")
def set_unit_visibility(class_id: str, unit_id: str, body: UnitVisibilityIn, staff: Staff = Depends(current_staff),
                        s: SchoolServices = Depends(services)) -> dict:
    return class_unit_out(s.learning.set_unit_hidden(staff, class_id, unit_id, body.hidden))


@staff_router.get("/classes/{class_id}/assignments")
def list_assignments(class_id: str, include_archived: bool = False, staff: Staff = Depends(current_staff),
                     s: SchoolServices = Depends(services)) -> dict:
    work = s.learning.assignments(staff, class_id, include_archived)
    return {"assignments": [work_assignment_out(w.assignment, w.unit) for w in work]}


@staff_router.post("/classes/{class_id}/assignments", status_code=201)
def create_assignment(class_id: str, body: AssignmentIn, staff: Staff = Depends(current_staff),
                      s: SchoolServices = Depends(services)) -> dict:
    data = AssignmentInput(body.kind, body.unit_id, body.title, body.section_id, body.note,
                           _day(body.due_on),
                           tuple(Exercise(**e.model_dump()) for e in body.exercises), tuple(body.student_ids), _day(body.opens_on))
    made = s.learning.create_for_classes(staff, [class_id, *body.also_class_ids], data)
    return work_assignment_out(made[0], s.learning.unit(made[0].unit_id))


@staff_router.patch("/assignments/{assignment_id}")
def edit_assignment(assignment_id: str, body: AssignmentEditIn, staff: Staff = Depends(current_staff),
                    s: SchoolServices = Depends(services)) -> dict:
    a = s.learning.edit_assignment(staff, assignment_id, body.title, body.note, _day(body.due_on), _day(body.opens_on))
    return work_assignment_out(a, s.learning.unit(a.unit_id))


@staff_router.post("/assignments/{assignment_id}/copy", status_code=201)
def copy_assignment(assignment_id: str, body: AssignmentCopyIn, staff: Staff = Depends(current_staff),
                    s: SchoolServices = Depends(services)) -> dict:
    made = s.learning.copy_assignment(staff, assignment_id, body.class_ids, _day(body.due_on), _day(body.opens_on))
    return {"assignments": [work_assignment_out(a, s.learning.unit(a.unit_id)) for a in made]}


@staff_router.post("/assignments/{assignment_id}/reopen")
def reopen_assignment(assignment_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    a = s.learning.reopen_assignment(staff, assignment_id)
    return work_assignment_out(a, s.learning.unit(a.unit_id))


@staff_router.post("/assignments/{assignment_id}/archive", status_code=204)
def archive_assignment(assignment_id: str, staff: Staff = Depends(current_staff),
                       s: SchoolServices = Depends(services)) -> Response:
    s.learning.archive_assignment(staff, assignment_id)
    return Response(status_code=204)


@staff_router.get("/classes/{class_id}/progress")
def class_progress(class_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    p = s.learning.class_progress(staff, class_id)
    return {
        "class": class_out(p.section),
        "assignments": [{"id": a.id, "title": a.title, "kind": str(a.kind), "exercise_count": len(a.exercises),
                         "student_ids": list(a.student_ids)} for a in p.assignments],
        "students": [
            # None: the work is for some other students only
            {**enrolled_out(e), "work": {a.id: status_out(p.status.get((e.student.id, a.id))) for a in p.assignments}}
            for e in p.students
        ],
    }


@staff_router.get("/classes/{class_id}/activity")
def class_activity(class_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    section, rows = s.learning.class_activity(staff, class_id)
    return {"class": class_out(section),
            "units": [{**unit_brief(u), **{k: v for k, v in a.__dict__.items() if k != "unit_id"}} for u, a in rows]}


# -------------------------------------------------------------- student side


def _learner(learner: Learner | None) -> Learner:
    if learner is None:
        raise NotFound("Choose your class first")
    return learner


@student_router.get("/home")
def student_home(learner: Learner | None = Depends(current_learner), s: SchoolServices = Depends(services)) -> dict:
    learner = _learner(learner)
    return {"class_id": learner.class_section_id, "signed_in": learner.student_id is not None,
            "assignments": [work_out(w) for w in s.learning.student_home(learner)],
            "completed_sections": sorted(s.learning.completed_sections(learner)), "best_scores": s.learning.best_scores(learner)}


@student_router.post("/sections/{section_id}/done", status_code=204)
def section_done(section_id: str, learner: Learner | None = Depends(current_learner),
                 s: SchoolServices = Depends(services)) -> Response:
    s.learning.complete_section(_learner(learner), section_id)
    return Response(status_code=204)
