"""A student's own work: to do, overdue, done, and looking back at it (see domain/school/my_work.py).

Only a signed-in student has a page of their own, and everything here is
looked up by that student's id: another student's attempt is "not found".
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta

from ...domain.errors import NotFound, PermissionDenied
from ...domain.school.class_questions import ClassQuestion
from ...domain.school.contests import Contest, Phase
from ...domain.school.daily_problem import DailyAnswer, DailyProblem
from ...domain.school.entities import ClassSection
from ...domain.school.learning import Assignment, AssignmentKind, CatalogSection, CatalogUnit
from ...domain.school.my_work import (
    FILTERS,
    ContestResult,
    ExerciseResult,
    ExerciseTry,
    Kind,
    QuizAnswer,
    QuizAttempt,
    Score,
    Status,
    WorkItem,
    by_due,
    by_exercise,
    exercise_score,
    is_overdue,
)
from .contests import SHOWN_DAYS_BEFORE
from .context import SchoolContext
from .learning import AssignedWork, LearningService
from .students import Learner, StudentAuthService

PAGE = 30               # history entries sent at a time
_KINDS = {AssignmentKind.SECTION: Kind.READING, AssignmentKind.QUIZ: Kind.QUIZ, AssignmentKind.EXERCISES: Kind.EXERCISES}


@dataclass(frozen=True)
class HistoryPage:
    items: list[WorkItem]
    total: int                      # with this filter
    today: date


@dataclass(frozen=True)
class Overview:
    todo: list[WorkItem]
    overdue: list[WorkItem]
    done: HistoryPage


@dataclass(frozen=True)
class QuizReview:
    item: WorkItem
    answers: list[QuizAnswer]
    again: Assignment | None        # the teacher's work this was for, if it is still set


@dataclass(frozen=True)
class ExerciseReview:
    item: WorkItem
    results: list[ExerciseResult]
    section_id: str | None
    again: Assignment | None


@dataclass(frozen=True)
class QuestionReview:
    question: ClassQuestion
    unit: CatalogUnit | None


class MyWorkService:
    def __init__(self, ctx: SchoolContext, learning: LearningService, auth: StudentAuthService) -> None:
        self.ctx = ctx
        self.learning = learning
        self.auth = auth

    # --------------------------------------------------------------- lists

    def overview(self, learner: Learner | None) -> Overview:
        student_id = _student(learner)
        classes = self.auth.classes_of(student_id)
        contests = self._contests(student_id, classes)
        waiting = [i for c in classes for i in self._class_work(student_id, c)] + self._coming_contests(student_id, contests, classes)
        return Overview(by_due([i for i in waiting if i.status != Status.OVERDUE]),
                        by_due([i for i in waiting if i.status == Status.OVERDUE]),
                        self._page(self._history(learner, classes, contests), 0))

    def history(self, learner: Learner | None, only: str = "", skip: int = 0) -> HistoryPage:
        student_id = _student(learner)
        classes = self.auth.classes_of(student_id)
        items = self._history(learner, classes, self._contests(student_id, classes))
        if only in FILTERS:
            items = [i for i in items if i.kind in FILTERS[only]]
        return self._page(items, skip)

    def class_of_work(self, learner: Learner | None, assignment_id: str) -> str:
        """Which of the student's classes a piece of open work is in, so that the page can go there."""
        student_id = _student(learner)
        work = self._open_work(student_id, assignment_id)
        if work is None:
            raise NotFound("Your teacher has closed this work")
        return work.class_section_id

    # -------------------------------------------------------- looking back

    def quiz(self, learner: Learner | None, attempt_id: int) -> QuizReview:
        """The result page of a quiz again: like then, with every right answer."""
        student_id = _student(learner)
        attempt = self.ctx.my_work.quiz_attempt(student_id, attempt_id)
        if attempt is None:
            raise NotFound("Quiz not found")
        assignment = self.ctx.learning.get_assignment(attempt.assignment_id) if attempt.assignment_id else None
        unit = self.ctx.catalog.unit(attempt.unit_id)
        again = self._open_work(student_id, assignment.id) if assignment else None
        item = replace(_quiz_item(attempt, assignment, unit), open=attempt.unit_id in self._visible(learner))
        return QuizReview(item, self.ctx.my_work.quiz_answers(attempt.id), again)

    def exercises(self, learner: Learner | None, day: date, place: str) -> ExerciseReview:
        """The exercises of one lesson section (or a unit, for old ones without a section) on one day."""
        student_id = _student(learner)
        low = datetime.combine(day, datetime.min.time())
        tries = [t for t in self.ctx.my_work.exercise_tries(student_id, low.timestamp(), (low + timedelta(days=1)).timestamp())
                 if _place(t) == place]
        if not tries:
            raise NotFound("Exercises not found")
        assigned = _Assigned(self._assignments(student_id, {t.class_id for t in tries if t.class_id}))
        item = self._exercise_item(day, tries, assigned)
        results = [replace(r, exercise=r.exercise or assigned.exercises.get(r.shown.key)) for r in by_exercise(tries)]
        work = assigned.for_keys({t.key for t in tries})
        return ExerciseReview(replace(item, open=tries[0].unit_id in self._visible(learner)), results, tries[0].section_id,
                              self._open_work(student_id, work.id) if work else None)

    def daily(self, learner: Learner | None, problem_id: str) -> tuple[DailyProblem, DailyAnswer]:
        found = self.ctx.my_work.daily_answers(_student(learner), problem_id)
        if not found:
            raise NotFound("Problem not found")
        return found[0]

    def question(self, learner: Learner | None, question_id: str) -> QuestionReview:
        student_id = _student(learner)
        q = self.ctx.class_questions.get(question_id)
        if q is None or q.student_id != student_id or q.answer is None:
            raise NotFound("Question not found")
        return QuestionReview(q, self.ctx.catalog.unit(q.unit_id))

    # ---------------------------------------------------- what is to be done

    def _class_work(self, student_id: str, section: ClassSection) -> list[WorkItem]:
        """The class's open work this student has not done yet."""
        visible = self.learning.visible_unit_ids(section.id)
        today = self.ctx.clock.today()
        return [self._work_item(w, section, w.assignment.unit_id in visible, today)
                for w in self.learning.student_home(Learner(section.id, student_id)) if not w.status.done]

    @staticmethod
    def _work_item(w: AssignedWork, section: ClassSection, is_open: bool, today: date) -> WorkItem:
        a, tried = w.assignment, w.status.tried
        status = Status.OVERDUE if is_overdue(a.due_on, today) else Status.STARTED if tried else Status.TODO
        return WorkItem(_KINDS[a.kind], a.id, a.title, status, note=a.note, unit=w.unit, class_id=section.id, due=a.due_on,
                        tried=Score(tried, len(a.exercises)) if tried else None, set_by_teacher=True, open=is_open)

    def _coming_contests(self, student_id: str, contests: list[Contest], classes: list[ClassSection]) -> list[WorkItem]:
        """Contests and mock exams that run now or start soon, until the student hands in."""
        handed_in = {i for i, e in self.ctx.contests.entered_by(student_id).items() if e.finished_at}
        now, mine = self.ctx.clock.now(), {c.id for c in classes}
        out = []
        for c in contests:
            phase = c.phase(now)
            if phase == Phase.ENDED or c.id in handed_in or not mine & set(c.class_ids) or c.starts_at - now > SHOWN_DAYS_BEFORE * 86400:
                continue
            status = Status.RUNNING if phase == Phase.RUNNING else Status.UPCOMING
            out.append(WorkItem(_contest_kind(c), c.id, c.title, status, due=date.fromtimestamp(c.starts_at), at=c.starts_at,
                                class_id=next(i for i in c.class_ids if i in mine)))
        return out

    # -------------------------------------------------------- what was done

    def _history(self, learner: Learner, classes: list[ClassSection], contests: list[Contest]) -> list[WorkItem]:
        """Everything the student did, newest first, in this and earlier years."""
        repo, student_id = self.ctx.my_work, learner.student_id
        attempts, tries = repo.quiz_attempts(student_id), repo.exercise_tries(student_id)
        class_ids = {c.id for c in classes} | {x.class_id for x in (*attempts, *tries) if x.class_id}
        assigned = _Assigned(self._assignments(student_id, class_ids))
        visible = self._visible(learner)
        items = [_quiz_item(a, assigned.by_id.get(a.assignment_id or ""), self.ctx.catalog.unit(a.unit_id)) for a in attempts]
        items += self._exercise_days(tries, assigned)
        items += [self._read_item(s, u, at, s in assigned.sections, u in visible) for s, u, at in repo.sections_read(student_id)]
        items += self._past_contests(student_id, contests, classes)
        items += [WorkItem(Kind.LIVE, g.id, g.title, Status.DONE, at=g.finished_at, score=Score(g.correct, g.asked))
                  for g in self.ctx.live_results.played_by(student_id)]
        items += [WorkItem(Kind.DAILY, d.id, "Problem of the day", Status.DONE, from_teacher=False, note=d.problem.question,
                           unit=self.ctx.catalog.unit(d.problem.unit_id), at=a.at, score=Score(int(a.correct), 1))
                  for d, a in repo.daily_answers(student_id)]
        items += [WorkItem(Kind.QUESTION, q.id, q.text, Status.DONE, from_teacher=False, unit=self.ctx.catalog.unit(q.unit_id),
                           at=q.answer.answered_at) for q in repo.answered_questions(student_id)]
        return sorted(items, key=lambda i: -(i.at or 0.0))

    def _exercise_days(self, tries: list[ExerciseTry], assigned: _Assigned) -> list[WorkItem]:
        days: dict[tuple[date, str], list[ExerciseTry]] = {}
        for t in tries:
            days.setdefault((date.fromtimestamp(t.at), _place(t)), []).append(t)
        return [self._exercise_item(day, group, assigned) for (day, _), group in days.items()]

    def _exercise_item(self, day: date, tries: list[ExerciseTry], assigned: _Assigned) -> WorkItem:
        unit = self.ctx.catalog.unit(tries[0].unit_id)
        section = unit.section(tries[0].section_id) if unit and tries[0].section_id else None
        work, results = assigned.for_keys({t.key for t in tries}), by_exercise(tries)
        title = work.title if work else _label(section) if section else unit.label if unit else "Exercises"
        return WorkItem(Kind.EXERCISES, f"{day.isoformat()}~{_place(tries[0])}", title, Status.DONE, from_teacher=work is not None,
                        unit=unit, at=max(t.at for t in tries), score=exercise_score(results),
                        tried=Score(len(results), len(results)))

    def _read_item(self, section_id: str, unit_id: str, at: float, from_teacher: bool, is_open: bool) -> WorkItem:
        unit = self.ctx.catalog.unit(unit_id)
        section = unit.section(section_id) if unit else None
        return WorkItem(Kind.READING, section_id, _label(section) if section else "Lesson", Status.DONE, from_teacher=from_teacher,
                        unit=unit, at=at, open=is_open and section is not None)

    def _past_contests(self, student_id: str, contests: list[Contest], classes: list[ClassSection]) -> list[WorkItem]:
        """Contests that are over for the student: handed in (no score before the end), ended, or missed."""
        now, mine = self.ctx.clock.now(), {c.id for c in classes}
        entries, joined = self.ctx.my_work.contest_entries(student_id), self.ctx.my_work.joined(student_id)
        handed_in = {i: e.finished_at for i, e in self.ctx.contests.entered_by(student_id).items() if e.finished_at}
        out = []
        for c in contests:
            entry: ContestResult | None = entries.get(c.id)
            was_there = any(joined.get(i, now) < c.ends_at for i in c.class_ids)
            if c.phase(now) == Phase.ENDED and (entry or was_there):
                out.append(WorkItem(_contest_kind(c), c.id, c.title, Status.DONE if entry else Status.NOT_TAKEN, at=c.ends_at,
                                    score=Score(entry.right, len(c.problems)) if entry else None,
                                    open=bool(entry or mine & set(c.class_ids))))
            elif c.phase(now) == Phase.RUNNING and c.id in handed_in:
                out.append(WorkItem(_contest_kind(c), c.id, c.title, Status.DONE, at=handed_in[c.id]))
        return out

    # -------------------------------------------------------------- helpers

    def _page(self, items: list[WorkItem], skip: int) -> HistoryPage:
        skip = max(0, skip)
        return HistoryPage(items[skip:skip + PAGE], len(items), self.ctx.clock.today())

    def _contests(self, student_id: str, classes: list[ClassSection]) -> list[Contest]:
        """Contests of the student's classes, and those they entered in a class they have left."""
        found = {c.id: c for c in self.ctx.contests.list({c.id for c in classes})}
        for contest_id in self.ctx.my_work.contest_entries(student_id):
            if contest_id not in found and (c := self.ctx.contests.get(contest_id)):
                found[contest_id] = c
        return list(found.values())

    def _assignments(self, student_id: str, class_ids: set[str]) -> list[Assignment]:
        return [a for i in sorted(class_ids) for a in self.ctx.learning.assignments(i, include_archived=True) if a.is_for(student_id)]

    def _open_work(self, student_id: str, assignment_id: str) -> Assignment | None:
        """Work the student can open now: still set, for them, in a class they are in, on a unit the class sees."""
        a = self.ctx.learning.get_assignment(assignment_id)
        if a is None or a.archived or not a.is_for(student_id) or not a.is_open(self.ctx.clock.today()):
            return None
        if a.class_section_id not in {c.id for c in self.auth.classes_of(student_id)}:
            return None
        return a if a.unit_id in self.learning.visible_unit_ids(a.class_section_id) else None

    def _visible(self, learner: Learner) -> set[str]:
        return self.learning.visible_unit_ids(learner.class_section_id)


class _Assigned:
    """The student's class work, to tell what they did for a teacher from what they did on their own."""

    def __init__(self, assignments: list[Assignment]) -> None:
        self.by_id = {a.id: a for a in assignments}
        self.sections = {a.section_id for a in assignments if a.kind == AssignmentKind.SECTION}
        sets = [a for a in assignments if a.kind == AssignmentKind.EXERCISES]
        self.exercises = {key: e for a in sets for key, e in zip(a.exercise_keys, a.exercises)}
        self._keys = [(a, set(a.exercise_keys)) for a in sets]

    def for_keys(self, keys: set[str]) -> Assignment | None:
        """The work most of these exercises were for."""
        best = max(self._keys, key=lambda x: len(x[1] & keys), default=None)
        return best[0] if best and best[1] & keys else None


def _student(learner: Learner | None) -> str:
    if learner is None or not learner.student_id:
        raise PermissionDenied("Sign in to see your work")
    return learner.student_id


def _place(t: ExerciseTry) -> str:
    return t.section_id or t.unit_id


def _label(section: CatalogSection) -> str:
    """Unnumbered parts of a unit (S1, S2 …) go by their title alone, as in the lesson list."""
    return section.title if section.number.startswith("S") else f"{section.number} {section.title}"


def _contest_kind(c: Contest) -> Kind:
    return Kind.MOCK if c.kind == "mock" else Kind.CONTEST


def _quiz_item(a: QuizAttempt, assignment: Assignment | None, unit: CatalogUnit | None) -> WorkItem:
    title = assignment.title if assignment else unit.label if unit else "Quiz"
    return WorkItem(Kind.QUIZ, str(a.id), title, Status.DONE, from_teacher=a.assignment_id is not None, unit=unit, at=a.at, score=a.score)
