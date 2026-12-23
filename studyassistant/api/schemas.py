"""Request bodies (validated by FastAPI) and response shapes for the school API.

Dates go in and out in the **Ethiopian calendar** as ``YYYY-MM-DD``; responses
also carry the Gregorian date. Domain objects are turned into plain dicts here,
so the HTTP shape can change without touching the domain.
"""

from __future__ import annotations

from datetime import date

from ..application.school.learning import AssignedWork, ClassUnit, WorkStatus
from ..application.school.students import ImportReport
from ..domain.school.learning import Assignment, CatalogUnit
from ..domain.school.awards import Badge, Streak
from ..domain.school.live_quiz import LiveGame, Standing
from ..domain.school.live_quiz import Phase as LivePhase
from ..domain.school.live_quiz import Player as LivePlayer
from ..domain.school.students import EnrolledStudent, Student
from pydantic import BaseModel, Field

from ..application.ports import AuditEntry
from ..domain.calendar import EthiopianDate
from ..domain.school.entities import (
    AcademicYear,
    ClassSection,
    School,
    SchoolType,
    Staff,
    StudentMode,
    Subject,
    TeachingAssignment,
    Term,
)

# ---------------------------------------------------------------- requests


class SchoolProfileIn(BaseModel):
    name_en: str = Field(min_length=2, max_length=120)
    school_type: SchoolType
    name_am: str = Field(default="", max_length=120)
    national_id: str = Field(default="", max_length=80)
    region: str = Field(default="", max_length=80)
    zone: str = Field(default="", max_length=80)
    woreda: str = Field(default="", max_length=80)
    phone: str = Field(default="", max_length=80)


class FirstAdminIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=8, max_length=128)


class SetupIn(BaseModel):
    school: SchoolProfileIn
    admin: FirstAdminIn


class LoginIn(BaseModel):
    username: str = Field(max_length=64)
    password: str = Field(max_length=128)


class ChangePasswordIn(BaseModel):
    current_password: str = Field(max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class SchoolUpdateIn(BaseModel):
    name_en: str | None = Field(default=None, min_length=2, max_length=120)
    name_am: str | None = Field(default=None, max_length=120)
    national_id: str | None = Field(default=None, max_length=80)
    school_type: SchoolType | None = None
    region: str | None = Field(default=None, max_length=80)
    zone: str | None = Field(default=None, max_length=80)
    woreda: str | None = Field(default=None, max_length=80)
    phone: str | None = Field(default=None, max_length=80)
    student_mode: StudentMode | None = None
    show_question_text: bool | None = None
    retention_years: int | None = Field(default=None, ge=1, le=20)
    tutoring_allowed: bool | None = None
    tutoring_own_students: bool | None = None
    teachers_approve_questions: bool | None = None
    # Turning on student sign-in stores children's names: the school must confirm guardians agreed.
    guardian_consent_confirmed: bool = False


class TermIn(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    starts_on: str = Field(description="Ethiopian calendar, YYYY-MM-DD")
    ends_on: str = Field(description="Ethiopian calendar, YYYY-MM-DD")


class AcademicYearIn(BaseModel):
    ec_year: int = Field(ge=1990, le=2100, description="e.g. 2019 for 2019 E.C.")
    starts_on: str = Field(description="Ethiopian calendar, YYYY-MM-DD, e.g. 2019-01-01")
    ends_on: str = Field(description="Ethiopian calendar, YYYY-MM-DD")
    terms: list[TermIn] = Field(default_factory=list, max_length=4, description="Default: two semesters")
    make_current: bool = False


class SubjectIn(BaseModel):
    code: str = Field(min_length=2, max_length=12)
    name_en: str = Field(min_length=2, max_length=60)
    name_am: str = Field(default="", max_length=60)
    book_ids: list[str] = Field(default_factory=list, max_length=20)


class ClassSectionIn(BaseModel):
    academic_year_id: str
    grade: str = Field(max_length=4)
    name: str = Field(min_length=1, max_length=4)
    homeroom_staff_id: str | None = None


class HomeroomIn(BaseModel):
    staff_id: str | None = None


class StaffIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=8, max_length=128)
    roles: list[str] = Field(min_length=1, max_length=5)


class RolesIn(BaseModel):
    roles: list[str] = Field(min_length=1, max_length=5)


class PasswordResetIn(BaseModel):
    new_password: str = Field(min_length=8, max_length=128)


class ActiveIn(BaseModel):
    active: bool


class TeachingAssignmentIn(BaseModel):
    staff_id: str
    class_section_id: str
    subject_id: str


# --------------------------------------------------------------- responses


def ec_date(value: date) -> dict:
    ec = EthiopianDate.from_gregorian(value)
    return {"ec": ec.iso(), "label_en": ec.label("en"), "label_am": ec.label("am"), "gregorian": value.isoformat()}


def school_out(s: School) -> dict:
    return {
        "id": s.id, "name_en": s.name_en, "name_am": s.name_am, "national_id": s.national_id,
        "school_type": s.school_type, "region": s.region, "zone": s.zone, "woreda": s.woreda, "phone": s.phone,
        "settings": {
            "student_mode": s.student_mode,
            "show_question_text": s.show_question_text,
            "retention_years": s.retention_years,
            "tutoring_allowed": s.tutoring_allowed,
            "tutoring_own_students": s.tutoring_own_students,
            "teachers_approve_questions": s.teachers_approve_questions,
        },
    }


def term_out(t: Term) -> dict:
    return {"id": t.id, "sequence": t.sequence, "name": t.name, "starts_on": ec_date(t.starts_on),
            "ends_on": ec_date(t.ends_on), "locked": t.locked}


def year_out(y: AcademicYear) -> dict:
    return {"id": y.id, "ec_year": y.ec_year, "label": y.label, "starts_on": ec_date(y.starts_on),
            "ends_on": ec_date(y.ends_on), "is_current": y.is_current, "terms": [term_out(t) for t in y.terms]}


def subject_out(s: Subject) -> dict:
    return {"id": s.id, "code": s.code, "name_en": s.name_en, "name_am": s.name_am,
            "book_ids": list(s.book_ids), "active": s.active}


def class_out(c: ClassSection) -> dict:
    return {"id": c.id, "academic_year_id": c.academic_year_id, "grade": c.grade, "name": c.name,
            "label": c.label, "homeroom_staff_id": c.homeroom_staff_id, "group": c.is_group}


def staff_out(s: Staff, *, with_permissions: bool = False) -> dict:
    out = {"id": s.id, "full_name": s.full_name, "username": s.username, "roles": sorted(s.roles),
           "active": s.active, "must_change_password": s.must_change_password}
    if with_permissions:
        out["permissions"] = sorted(s.permissions)
    return out


def assignment_out(a: TeachingAssignment) -> dict:
    return {"id": a.id, "staff_id": a.staff_id, "class_section_id": a.class_section_id, "subject_id": a.subject_id}


def audit_out(e: AuditEntry) -> dict:
    return {"id": e.id, "at": e.at, "actor_staff_id": e.actor_staff_id, "action": e.action,
            "target_type": e.target_type, "target_id": e.target_id, "details": e.details}


# ------------------------------------------------------------------ students


class StudentUpdateIn(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    sex: str | None = Field(default=None, max_length=10)
    guardian_name: str | None = Field(default=None, max_length=120)
    guardian_phone: str | None = Field(default=None, max_length=30)


class TransferIn(BaseModel):
    class_id: str


class IssueCardsIn(BaseModel):
    address: str = Field(default="", max_length=80, pattern=r"^(https?://[A-Za-z0-9.\-]+(:\d{1,5})?)?$")  # for the QR code
    student_ids: list[str] | None = Field(default=None, max_length=1000)


class StudentLoginIn(BaseModel):
    login_id: str = Field(max_length=20)
    password: str = Field(max_length=128)


class StudentPasswordIn(BaseModel):
    current_password: str = Field(max_length=128)
    new_password: str = Field(max_length=128)


class SwitchClassIn(BaseModel):
    class_id: str = Field(max_length=64)


def student_out(s: Student) -> dict:
    return {"id": s.id, "full_name": s.full_name, "sex": str(s.sex), "guardian_name": s.guardian_name,
            "guardian_phone": s.guardian_phone, "login_id": s.login_id, "has_password": s.has_password}


def enrolled_out(e: EnrolledStudent) -> dict:
    return {**student_out(e.student), "roster_no": e.enrollment.roster_no, "enrollment_id": e.enrollment.id}


def import_report_out(r: ImportReport) -> dict:
    return {
        "ok": r.ok, "committed": r.committed, "created": r.created, "updated": r.updated,
        "rows": [{"line": x.line, "action": x.action, "class_label": x.class_label, "roster_no": x.roster_no,
                  "full_name": x.full_name, "errors": x.errors} for x in r.rows],
    }


# ------------------------------------------------------------------ learning


class UnitVisibilityIn(BaseModel):
    hidden: bool | None  # None: follow the school-wide setting


class ExerciseIn(BaseModel):
    question: str = Field(max_length=1200)
    label: str = Field(default="", max_length=20)
    group: str = Field(default="", max_length=80)
    context: str = Field(default="", max_length=600)
    type: str = Field(pattern="^(choice|tf|open)$")
    options: list[str] = Field(default_factory=list, max_length=6)
    page: int | None = None


class AssignmentIn(BaseModel):
    kind: str = Field(pattern="^(section|quiz|exercises)$")
    unit_id: str
    section_id: str | None = None
    title: str = Field(default="", max_length=160)
    note: str = Field(default="", max_length=1000)
    due_on: str | None = Field(default=None, description="Ethiopian date, YYYY-MM-DD")
    exercises: list[ExerciseIn] = Field(default_factory=list, max_length=100)
    student_ids: list[str] = Field(default_factory=list, max_length=200)   # empty: the whole class
    opens_on: str | None = Field(default=None, description="Ethiopian date from which students see it; empty: at once")
    also_class_ids: list[str] = Field(default_factory=list, max_length=30)  # the same work for other classes too


class AssignmentEditIn(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    note: str = Field(default="", max_length=1000)
    due_on: str | None = None
    opens_on: str | None = None


class AssignmentCopyIn(BaseModel):
    class_ids: list[str] = Field(min_length=1, max_length=30)
    due_on: str | None = None
    opens_on: str | None = None


def unit_brief(u: CatalogUnit | None) -> dict | None:
    return None if u is None else {"id": u.id, "grade": u.grade, "number": u.number, "title": u.title, "label": u.label}


def class_unit_out(c: ClassUnit) -> dict:
    return {**unit_brief(c.unit), "hidden": c.hidden, "hidden_school_wide": c.hidden_school_wide,
            "class_choice": None if c.class_choice is None else ("hidden" if c.class_choice else "shown"),
            "sections": [{"id": s.id, "number": s.number, "title": s.title} for s in c.unit.sections]}


def work_assignment_out(a: Assignment, unit: CatalogUnit | None = None) -> dict:
    section = unit.section(a.section_id) if (unit and a.section_id) else None
    return {"id": a.id, "class_section_id": a.class_section_id, "kind": str(a.kind), "unit": unit_brief(unit),
            "section": {"id": section.id, "number": section.number, "title": section.title} if section else None,
            "title": a.title, "note": a.note, "due_on": ec_date(a.due_on) if a.due_on else None, "archived": a.archived,
            "opens_on": ec_date(a.opens_on) if a.opens_on else None,
            "exercise_count": len(a.exercises), "student_ids": list(a.student_ids)}


def status_out(st: WorkStatus | None) -> dict | None:
    if st is None:
        return None
    out = {"done": st.done, "best_score": st.best_score, "total": st.total}
    return out if st.tried is None else {**out, "tried": st.tried, "right": st.right}


def work_out(w: AssignedWork) -> dict:
    a, tried = w.assignment, w.status.tried_keys if w.status else frozenset()
    exercises = [{"question": e.question, "label": e.label, "group": e.group, "context": e.context, "type": e.type,
                  "options": list(e.options), "page": e.page, "tried": key in tried}
                 for e, key in zip(a.exercises, a.exercise_keys)]
    out = work_assignment_out(a, w.unit)
    del out["student_ids"]              # students do not see who else the work is for
    return {**out, "status": status_out(w.status), "exercises": exercises}


# ------------------------------------------------------------- question bank


class BankQuestionIn(BaseModel):
    question: str = Field(max_length=600)
    options: list[str] = Field(min_length=4, max_length=4)
    answer_index: int = Field(ge=0, le=3)
    explanation: str = Field(default="", max_length=1000)
    section_id: str | None = None


class GenerateIn(BaseModel):
    count: int = Field(default=5, ge=1, le=10)


class WriteAheadIn(BaseModel):
    on: bool


class ReviewIn(BaseModel):
    approve: bool


def bank_question_out(q) -> dict:
    return {
        "id": q.id, "unit_id": q.unit_id, "section_id": q.section_id, "question": q.question,
        "options": list(q.options), "answer_index": q.answer_index, "explanation": q.explanation,
        "source": q.source, "status": str(q.status), "checked_by": str(q.checked_by),
        "written_by_staff": q.created_by is not None, "reviewed": q.reviewed_by is not None,
    }


def bank_unit_out(b) -> dict:
    return {**unit_brief(b.unit), "counts": {k: b.counts.get(k, 0) for k in ("draft", "approved", "rejected")},
            "ready": b.ready}


def job_out(j) -> dict:
    return {"id": j.id, "kind": j.kind, "target": j.target, "state": j.state, "message": j.message,
            "created_at": j.created_at}


# --------------------------------------------------------------- live quiz


class LiveQuizIn(BaseModel):
    class_id: str
    unit_id: str
    count: int = Field(default=10, ge=3, le=20)
    seconds: int = Field(default=20, ge=10, le=120)


class LiveJoinIn(BaseModel):
    code: str = Field(min_length=4, max_length=12)
    name: str = Field(default="", max_length=40)


class LiveAnswerIn(BaseModel):
    question: int = Field(ge=0)
    choice: int = Field(ge=0, le=5)


def _live_common(g: LiveGame) -> dict:
    q = g.question
    out = {"code": g.code, "phase": str(g.phase), "class_label": g.class_label, "unit_label": g.unit_label,
           "seconds": g.seconds, "seconds_left": g.seconds_left(), "ms_left": int(g.time_left() * 1000), "index": g.index, "total": len(g.questions),
           "players": len(g.players), "answered": g.answered() if q else 0}
    if q and g.phase in (LivePhase.QUESTION, LivePhase.REVEAL):
        out["question"] = {"text": q.question, "options": list(q.options)}
    if q and g.phase == LivePhase.REVEAL:
        out["question"].update(answer_index=q.answer_index, explanation=q.explanation, counts=g.choice_counts())
    return out


def _standing(s: Standing, total: int) -> dict:
    return {"rank": s.rank, "name": s.player.name, "score": s.player.score, "correct": s.player.correct, "of": total}


def live_host_out(g: LiveGame) -> dict:
    """The board: everything the class may see, plus the names of who joined."""
    out = {"id": g.id, **_live_common(g), "names": [p.name for p in g.player_list()]}
    asked = g.index + 1
    if g.phase == LivePhase.REVEAL:
        out["leaders"] = [_standing(s, asked) for s in g.standings()[:5]]
    if g.phase == LivePhase.FINISHED:
        out["standings"] = [_standing(s, asked) for s in g.standings()]
    return out


def live_player_out(g: LiveGame, p: LivePlayer) -> dict:
    """One student's screen. The right answer is only sent once the question is closed."""
    out = {**_live_common(g), "name": p.name, "score": p.score}
    mine = p.answers.get(g.index)
    out["my_choice"] = mine.choice if mine else None
    if g.phase == LivePhase.REVEAL:
        out.update(correct=bool(mine and mine.correct), points=mine.points if mine else 0, rank=g.rank_of(p))
    if g.phase == LivePhase.FINISHED:
        out.update(rank=g.rank_of(p), correct_count=p.correct, asked=g.index + 1,
                   podium=[_standing(s, g.index + 1) for s in g.standings()[:3]],
                   game_id=g.id if p.student_id and g.asked > 0 else None)  # to look back at the answers
    return out


# ----------------------------------------------------------- streaks, badges


def streak_out(s: Streak) -> dict:
    return {"weeks": s.weeks, "this_week": s.this_week, "recent": list(s.recent)}


def badge_out(b: Badge) -> dict:
    return {"key": b.key, "kind": str(b.kind), "count": b.count, "unit": unit_brief(b.unit),
            "earned": ec_date(date.fromtimestamp(b.earned_at))}
