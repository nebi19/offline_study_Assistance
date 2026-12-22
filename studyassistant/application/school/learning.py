"""Per-class learning: units a class sees, work set by teachers, and progress.

Activity itself (questions asked, quizzes, checked exercises) is recorded by
the study assistant with the class and student attached; this module decides
what a class sees and reports on what it did.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from ...domain.errors import Conflict, NotFound, PermissionDenied, ValidationFailed
from ...domain.school.entities import ClassSection, Staff
from ...domain.school.learning import Assignment, AssignmentKind, CatalogUnit, Exercise
from ...domain.school.question_bank import MIN_BANK_QUIZ, QuestionStatus
from ...domain.school.roles import Permission
from ...domain.school.students import EnrolledStudent
from ..ports import ExerciseResult, QuizResult, UnitActivity
from .context import SchoolContext
from .students import Learner


@dataclass(frozen=True)
class ClassUnit:
    unit: CatalogUnit
    hidden: bool              # what the class sees
    hidden_school_wide: bool  # the school-wide setting
    class_choice: bool | None  # this class's own choice (None: follows the school)


@dataclass(frozen=True)
class AssignmentInput:
    kind: str
    unit_id: str
    title: str = ""
    section_id: str | None = None
    note: str = ""
    due_on: date | None = None
    exercises: tuple[Exercise, ...] = ()
    student_ids: tuple[str, ...] = ()   # only these students of the class; empty: everyone


@dataclass(frozen=True)
class WorkStatus:
    done: bool
    best_score: int | None = None
    total: int | None = None
    at: float | None = None
    tried: int | None = None          # exercises: how many were answered, and marked right
    right: int | None = None
    tried_keys: frozenset[str] = frozenset()


@dataclass(frozen=True)
class AssignedWork:
    assignment: Assignment
    unit: CatalogUnit | None
    status: WorkStatus | None = None  # only for a signed-in student


@dataclass
class ClassProgress:
    section: ClassSection
    assignments: list[Assignment]
    students: list[EnrolledStudent]
    status: dict[tuple[str, str], WorkStatus] = field(default_factory=dict)  # (student_id, assignment_id)


class LearningService:
    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    # ------------------------------------------------------------ visibility

    def class_units(self, actor: Staff, class_id: str) -> tuple[ClassSection, list[ClassUnit]]:
        section = self._class(actor, class_id, Permission.UNITS_MANAGE, Permission.INSIGHTS_VIEW)
        return section, self._units_of(section)

    def set_unit_hidden(self, actor: Staff, class_id: str, unit_id: str, hidden: bool | None) -> ClassUnit:
        """Show or hide a unit for one class. ``None`` follows the school-wide setting again."""
        with self.ctx.tx.transaction():
            section = self.ctx.require_class(actor, Permission.UNITS_MANAGE, class_id)
            self._unit_for(section, unit_id)
            self.ctx.learning.set_class_visibility(section.id, unit_id, hidden, self.ctx.clock.now())
            self.ctx.log(actor, "class.unit_visibility", "class_section", section.id, unit_id=unit_id, hidden=hidden)
        return next(u for u in self._units_of(section) if u.unit.id == unit_id)

    def visible_unit_ids(self, class_id: str) -> set[str]:
        """Units students of this class may open.

        Their own grade follows the class's choices; other grades (for
        revision) follow the school-wide setting.
        """
        section = self.ctx.class_section(class_id)
        school_hidden = self.ctx.learning.school_hidden_units()
        own = {u.unit.id for u in self._units_of(section) if not u.hidden}
        others = {u.id for u in self.ctx.catalog.units() if u.grade != section.grade and u.id not in school_hidden}
        return own | others

    # ----------------------------------------------------------- assignments

    def create_assignment(self, actor: Staff, class_id: str, data: AssignmentInput) -> Assignment:
        """Set work for a class. A unit hidden from the class is opened for it.

        Quiz work needs approved questions: what counts for a class has been read by a person.
        """
        with self.ctx.tx.transaction():
            section = self.ctx.require_class(actor, Permission.UNITS_MANAGE, class_id)
            unit = self._unit_for(section, data.unit_id)
            if data.kind == AssignmentKind.QUIZ and not self._quiz_ready(unit.id):
                raise Conflict(f"{unit.label} needs {MIN_BANK_QUIZ} approved questions in the question bank "
                               "before you can set a quiz on it")
            if data.kind != AssignmentKind.QUIZ and data.section_id and unit.section(data.section_id) is None:
                raise ValidationFailed("That section is not in this unit")
            title = data.title.strip() or _default_title(unit, data)
            if data.student_ids:
                in_class = {e.student.id for e in self.ctx.students.in_class(section.id)}
                if not set(data.student_ids) <= in_class:
                    raise ValidationFailed("Work can only be set for students of this class")
            assignment = Assignment(
                self.ctx.ids.new_id(), section.id, data.kind, unit.id, title, actor.id,
                data.section_id, data.note, data.due_on, exercises=data.exercises, student_ids=tuple(data.student_ids),
            )
            if unit.id not in self.visible_unit_ids(section.id):
                self.ctx.learning.set_class_visibility(section.id, unit.id, False, self.ctx.clock.now())
            self.ctx.learning.add_assignment(assignment, self.ctx.clock.now())
            self.ctx.log(actor, "assignment.created", "assignment", assignment.id,
                         class_section_id=section.id, kind=str(assignment.kind), unit_id=unit.id,
                         students=len(assignment.student_ids) or "class")
        return assignment

    def assignments(self, actor: Staff, class_id: str, include_archived: bool = False) -> list[AssignedWork]:
        section = self._class(actor, class_id, Permission.UNITS_MANAGE, Permission.INSIGHTS_VIEW)
        return [AssignedWork(a, self.ctx.catalog.unit(a.unit_id))
                for a in self.ctx.learning.assignments(section.id, include_archived)]

    def archive_assignment(self, actor: Staff, assignment_id: str) -> None:
        with self.ctx.tx.transaction():
            assignment = self.ctx.learning.get_assignment(assignment_id)
            if assignment is None:
                raise NotFound("Assignment not found")
            self.ctx.require_class(actor, Permission.UNITS_MANAGE, assignment.class_section_id)
            self.ctx.learning.archive_assignment(assignment_id)
            self.ctx.log(actor, "assignment.archived", "assignment", assignment_id)

    # -------------------------------------------------------------- reports

    def class_progress(self, actor: Staff, class_id: str) -> ClassProgress:
        """Who has done which assignment (signed-in students only)."""
        section = self.ctx.require_class(actor, Permission.INSIGHTS_VIEW, class_id)
        progress = ClassProgress(section, self.ctx.learning.assignments(section.id),
                                 self.ctx.students.in_class(section.id))
        done = self.ctx.learning.completed_sections(section.id)
        quizzes = self.ctx.learning.quiz_results(section.id)
        tried = self.ctx.learning.exercise_results(section.id)
        for e in progress.students:
            for a in progress.assignments:
                if a.is_for(e.student.id):   # work for some students only has no status for the others
                    progress.status[(e.student.id, a.id)] = _status(a, e.student.id, done, quizzes, tried)
        return progress

    def class_activity(self, actor: Staff, class_id: str) -> tuple[ClassSection, list[tuple[CatalogUnit, UnitActivity]]]:
        """Questions, quizzes and exercises per unit for a class (works without student sign-in)."""
        section = self.ctx.require_class(actor, Permission.INSIGHTS_VIEW, class_id)
        by_unit = {a.unit_id: a for a in self.ctx.learning.class_activity(section.id)}
        units = [u.unit for u in self._units_of(section)]
        return section, [(u, by_unit.get(u.id, UnitActivity(u.id))) for u in units]

    # ---------------------------------------------------------- student side

    def student_home(self, learner: Learner) -> list[AssignedWork]:
        """Open work for the learner's class, newest due date first; with status when signed in."""
        assignments = [a for a in self.ctx.learning.assignments(learner.class_section_id) if a.is_for(learner.student_id)]
        done, quizzes, tried = {}, [], {}
        if learner.student_id:
            done = self.ctx.learning.completed_sections(learner.class_section_id, learner.student_id)
            quizzes = self.ctx.learning.quiz_results(learner.class_section_id, learner.student_id)
            tried = self.ctx.learning.exercise_results(learner.class_section_id, learner.student_id)
        work = [
            AssignedWork(a, self.ctx.catalog.unit(a.unit_id),
                         _status(a, learner.student_id, done, quizzes, tried) if learner.student_id else None)
            for a in assignments
        ]
        return sorted(work, key=lambda w: (w.assignment.due_on is None, w.assignment.due_on or date.max))

    def complete_section(self, learner: Learner, section_id: str) -> None:
        if not learner.student_id:
            raise PermissionDenied("Sign in to save your progress")
        unit_id = section_id.rsplit(":s", 1)[0]
        if unit_id not in self.visible_unit_ids(learner.class_section_id):
            raise NotFound("Section not found")
        unit = self.ctx.catalog.unit(unit_id)
        if unit is None or unit.section(section_id) is None:
            raise NotFound("Section not found")
        with self.ctx.tx.transaction():
            self.ctx.learning.complete_section(learner.student_id, section_id, unit_id,
                                               learner.class_section_id, self.ctx.clock.now())

    def completed_sections(self, learner: Learner) -> set[str]:
        if not learner.student_id:
            return set()
        done = self.ctx.learning.completed_sections(learner.class_section_id, learner.student_id)
        return {section_id for (_, section_id) in done}

    def best_scores(self, learner: Learner) -> dict[str, int]:
        """A signed-in student's best quiz per unit, in percent, whichever computer it was taken on."""
        best: dict[str, int] = {}
        for q in self.ctx.learning.quiz_results_of([learner.student_id] if learner.student_id else []):
            if q.total:
                best[q.unit_id] = max(best.get(q.unit_id, 0), round(100 * q.score / q.total))
        return best

    def assignment_for(self, learner: Learner, assignment_id: str) -> Assignment:
        """An open assignment of the learner's class (to link a quiz attempt to it)."""
        a = self.ctx.learning.get_assignment(assignment_id)
        if a is None or a.archived or a.class_section_id != learner.class_section_id or not a.is_for(learner.student_id):
            raise NotFound("Assignment not found")
        return a

    def quiz_waits_for_teacher(self, learner: Learner, unit_id: str) -> bool:
        """The class has quiz work on this unit but too few approved questions are left.

        The AI must not fill in then: its unread questions would count for the work.
        """
        return not self._quiz_ready(unit_id) and any(
            a.kind == AssignmentKind.QUIZ and a.unit_id == unit_id and a.is_for(learner.student_id)
            for a in self.ctx.learning.assignments(learner.class_section_id))

    def unit(self, unit_id: str) -> CatalogUnit | None:
        return self.ctx.catalog.unit(unit_id)

    # --------------------------------------------------------------- helpers

    def _class(self, actor: Staff, class_id: str, *permissions: Permission) -> ClassSection:
        permission = next((p for p in permissions if actor.can(p)), permissions[0])
        return self.ctx.require_class(actor, permission, class_id)

    def _quiz_ready(self, unit_id: str) -> bool:
        return self.ctx.bank.counts().get(unit_id, {}).get(QuestionStatus.APPROVED, 0) >= MIN_BANK_QUIZ

    def _units_of(self, section: ClassSection) -> list[ClassUnit]:
        school_hidden = self.ctx.learning.school_hidden_units()
        choices = self.ctx.learning.class_visibility(section.id)
        units = sorted((u for u in self.ctx.catalog.units() if u.grade == section.grade), key=lambda u: (u.number, u.id))
        return [
            ClassUnit(u, choices.get(u.id, u.id in school_hidden), u.id in school_hidden, choices.get(u.id))
            for u in units
        ]

    def _unit_for(self, section: ClassSection, unit_id: str) -> CatalogUnit:
        unit = self.ctx.catalog.unit(unit_id)
        if unit is None:
            raise NotFound("Unit not found")
        if unit.grade != section.grade:
            raise ValidationFailed(f"{unit.label} is for grade {unit.grade}, not {section.label}")
        return unit


def _default_title(unit: CatalogUnit, data: AssignmentInput) -> str:
    if data.kind == AssignmentKind.QUIZ:
        return f"Practice quiz: {unit.label}"
    section = unit.section(data.section_id or "")
    where = f"{section.number} {section.title}" if section else unit.label
    if data.kind == AssignmentKind.EXERCISES:
        groups = list(dict.fromkeys(e.group for e in data.exercises if e.group))
        return f"{groups[0]}: {where}"[:160] if len(groups) == 1 else f"Exercises: {where}"
    return f"Read {where}"


def _status(a: Assignment, student_id: str | None, done: dict[tuple[str, str], float],
            quizzes: list[QuizResult], tried: dict[tuple[str, str], ExerciseResult]) -> WorkStatus:
    if a.kind == AssignmentKind.SECTION:
        at = done.get((student_id or "", a.section_id or ""))
        return WorkStatus(at is not None, at=at)
    if a.kind == AssignmentKind.EXERCISES:
        # Done means every one was tried: the app cannot mark answers in words right or wrong.
        results = {k: tried[(student_id or "", k)] for k in a.exercise_keys if (student_id or "", k) in tried}
        return WorkStatus(len(results) == len(a.exercises), at=max((r.at for r in results.values()), default=None),
                          tried=len(results), right=sum(r.right for r in results.values()), tried_keys=frozenset(results))
    mine = [q for q in quizzes if q.student_id == student_id and q.assignment_id == a.id and q.total]
    if not mine:
        return WorkStatus(False)
    best = max(mine, key=lambda q: q.score / q.total)
    return WorkStatus(True, best.score, best.total, max(q.submitted_at for q in mine))
