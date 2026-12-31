"""What students answered in a piece of class work, and the teacher's short note to a student about it."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from enum import StrEnum

from ...domain.errors import NotFound, PermissionDenied, ValidationFailed
from ...domain.school.entities import ClassSection, Staff
from ...domain.school.learning import Assignment, AssignmentKind
from ...domain.school.my_work import NOT_ANSWERED, by_exercise
from ...domain.school.review import question_key
from ...domain.school.roles import Permission
from ...domain.school.students import EnrolledStudent
from ..ports import WorkNote
from .context import SchoolContext
from .students import Learner

MAX_NOTE = 500


class Mark(StrEnum):
    RIGHT = "right"
    WRONG = "wrong"
    UNSURE = "unsure"       # an answer in words, or one only the AI called wrong: the teacher decides


@dataclass(frozen=True)
class Answer:
    mark: Mark
    given: str              # "" when left empty; None is never used, so pages need no check
    right: str
    tries: int = 1
    saved: bool = True      # False: only the result was kept


@dataclass(frozen=True)
class AskedItem:
    key: str
    text: str
    label: str = ""
    context: str = ""
    right: int = 0
    answered: int = 0
    common_wrong: str = ""  # the same wrong answer from at least two students: a likely misunderstanding
    common_wrong_count: int = 0


@dataclass(frozen=True)
class AnswerRow:
    enrolled: EnrolledStudent
    answers: dict[str, Answer]
    note: WorkNote | None


@dataclass(frozen=True)
class AnswerBoard:
    section: ClassSection
    assignment: Assignment
    items: list[AskedItem]
    rows: list[AnswerRow]


class AnswersService:
    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    def board(self, actor: Staff, assignment_id: str) -> AnswerBoard:
        a, section = self._work(actor, assignment_id, Permission.INSIGHTS_VIEW)
        if a.kind == AssignmentKind.SECTION:
            raise ValidationFailed("Reading has no answers to look at")
        read = self._exercises if a.kind == AssignmentKind.EXERCISES else self._quiz
        items: dict[str, AskedItem] = {}
        if a.kind == AssignmentKind.EXERCISES:
            items = {k: AskedItem(k, e.question, e.label, e.context) for k, e in zip(a.exercise_keys, a.exercises)}
        notes = {n.student_id: n for n in self.ctx.work_notes.for_assignment(a.id)}
        rows = [AnswerRow(e, read(a, e.student.id, items), notes.get(e.student.id))
                for e in self.ctx.students.in_class(section.id) if a.is_for(e.student.id)]
        return AnswerBoard(section, a, [_counted(i, rows) for i in items.values()], rows)

    def write_note(self, actor: Staff, assignment_id: str, student_id: str, text: str) -> WorkNote | None:
        """The note on this work, replaced; an empty text takes it back."""
        text = (text or "").strip()
        if len(text) > MAX_NOTE:
            raise ValidationFailed(f"The note must be at most {MAX_NOTE} characters")
        with self.ctx.tx.transaction():
            a, section = self._work(actor, assignment_id, Permission.UNITS_MANAGE)
            if not a.is_for(student_id) or student_id not in {e.student.id for e in self.ctx.students.in_class(section.id)}:
                raise NotFound("Student not found")
            note = WorkNote(a.id, student_id, actor.id, text, self.ctx.clock.now()) if text else None
            if note:
                self.ctx.work_notes.save(note)
            else:
                self.ctx.work_notes.remove(a.id, student_id)
            self.ctx.log(actor, "assignment.note", "assignment", a.id, student_id=student_id, removed=note is None)
        return note

    def notes_for(self, learner: Learner | None) -> list[tuple[WorkNote, Assignment, str]]:
        """A signed-in student's notes, newest first, with the work and the teacher's name."""
        if learner is None or not learner.student_id:
            raise PermissionDenied("Sign in to see your teacher's notes")
        out = []
        for n in self.ctx.work_notes.for_student(learner.student_id):
            a = self.ctx.learning.get_assignment(n.assignment_id)
            teacher = self.ctx.staff.get(n.staff_id) if n.staff_id else None
            if a:
                out.append((n, a, teacher.full_name if teacher else ""))
        return out

    # -------------------------------------------------------------- helpers

    def _work(self, actor: Staff, assignment_id: str, permission: Permission) -> tuple[Assignment, ClassSection]:
        a = self.ctx.learning.get_assignment(assignment_id)
        if a is None:
            raise NotFound("Assignment not found")
        return a, self.ctx.require_class(actor, permission, a.class_section_id)

    def _exercises(self, a: Assignment, student_id: str, items: dict[str, AskedItem]) -> dict[str, Answer]:
        # Only in this class: what a student did in a teacher's private group stays there.
        tries = [t for t in self.ctx.my_work.exercise_tries(student_id) if t.key in items and t.class_id == a.class_section_id]
        shown = dict(zip(a.exercise_keys, a.exercises))
        out = {}
        for r in by_exercise(tries):
            t, options = r.shown, shown[r.shown.key].options
            sure = t.checked_by != "model"
            mark = Mark.RIGHT if r.correct else Mark.WRONG if r.correct is False and sure else Mark.UNSURE
            out[t.key] = Answer(mark, _option(options, t.choice) or t.text, _option(options, t.right_choice) or t.right_text, r.tries, t.saved)
        return out

    def _quiz(self, a: Assignment, student_id: str, items: dict[str, AskedItem]) -> dict[str, Answer]:
        """The student's best attempt, the one the class list shows. Quizzes differ, so ``items`` grows."""
        mine = [t for t in self.ctx.my_work.quiz_attempts(student_id) if t.assignment_id == a.id]
        if not mine:
            return {}
        best = max(mine, key=lambda t: (t.score.right / t.score.total, t.at))
        out = {}
        for q in self.ctx.my_work.quiz_answers(best.id):
            if q.correct is None:
                continue                    # from before results were kept per question
            key = question_key(q.question, q.options)
            items.setdefault(key, AskedItem(key, q.question))
            given = "" if q.chosen in (None, NOT_ANSWERED) else q.options[q.chosen]
            out[key] = Answer(Mark.RIGHT if q.correct else Mark.WRONG, given, q.options[q.right], len(mine), q.chosen is not None)
        return out


def _option(options: tuple[str, ...], place: int | None) -> str:
    return options[place] if place is not None and 0 <= place < len(options) else ""


def _counted(item: AskedItem, rows: list[AnswerRow]) -> AskedItem:
    given = [r.answers[item.key] for r in rows if item.key in r.answers]
    [(wrong, n)] = Counter(a.given for a in given if a.mark == Mark.WRONG and a.given).most_common(1) or [("", 0)]
    return AskedItem(item.key, item.text, item.label, item.context, sum(a.mark == Mark.RIGHT for a in given), len(given),
                     wrong if n > 1 else "", n if n > 1 else 0)
