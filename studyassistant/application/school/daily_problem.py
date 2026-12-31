"""Daily problem and class league (see domain/school/daily_problem.py).

Nobody has to prepare anything: the first page that asks for a day's problem
picks it from the grade's approved bank questions, and it is kept for that day.
Only school classes take part; a member of a tutoring group answers for the
school class they are enrolled in.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, timedelta

from ...domain.errors import Conflict, NotFound, PermissionDenied, ValidationFailed
from ...domain.school.awards import week_of
from ...domain.school.contests import Phase, Problem
from ...domain.school.daily_problem import (
    ClassEntry,
    DailyAnswer,
    DailyProblem,
    LeagueRow,
    Tally,
    day_streak,
    league,
    pick,
)
from ...domain.school.entities import AcademicYear, ClassSection, Staff, StudentMode, Term, grade_order
from ...domain.school.learning import CatalogUnit
from ...domain.school.question_bank import BankQuestion, QuestionStatus
from ...domain.school.roles import Permission
from .context import SchoolContext, require
from .students import Learner

SWITCH = "daily_problem"         # system state; "off" switches it off for the school
RECENT_DAYS = 7


@dataclass(frozen=True)
class Leagues:
    week: list[LeagueRow]
    term: list[LeagueRow]        # empty outside terms


@dataclass(frozen=True)
class PastDay:
    daily: DailyProblem
    mine: Tally                  # in the classes this staff member sees


@dataclass(frozen=True)
class GradeBoard:
    grade: str
    available: int               # approved questions to choose from
    today: DailyProblem | None
    unit: CatalogUnit | None     # of today's problem
    replaceable: bool            # nobody has answered, and there is another question
    students: int                # in the classes this staff member sees
    mine: Tally                  # today, in those classes
    leagues: Leagues
    recent: list[PastDay]


@dataclass(frozen=True)
class DailyBoard:
    on: bool
    signed_in: bool              # students need to sign in to take part
    grades: list[GradeBoard]


@dataclass(frozen=True)
class StudentDaily:
    daily: DailyProblem
    unit: CatalogUnit | None
    student_id: str
    class_id: str
    answer: DailyAnswer | None
    streak: int
    leagues: Leagues


class DailyProblemService:
    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    # --------------------------------------------------------------- staff

    def is_on(self) -> bool:
        return self.ctx.state.get(SWITCH) != "off"

    def set_on(self, actor: Staff, on: bool) -> None:
        require(actor, Permission.SCHOOL_MANAGE)
        with self.ctx.tx.transaction():
            self.ctx.state.set(SWITCH, "on" if on else "off", self.ctx.clock.now())
            self.ctx.log(actor, "daily_problem.switched", "school", "", on=on)

    def board(self, actor: Staff) -> DailyBoard:
        require(actor, Permission.INSIGHTS_VIEW)
        school = self.ctx.schools.get()
        signed_in = bool(school and school.student_mode == StudentMode.SIGNED_IN)
        if not self.is_on():
            return DailyBoard(False, signed_in, [])
        mine = self._my_classes(actor)
        return DailyBoard(True, signed_in, [self._grade_board(grade, classes) for grade, classes in mine.items()])

    def replace_today(self, actor: Staff, problem_id: str) -> DailyProblem:
        """Another problem for today, while nobody has answered. ``problem_id`` is the one the teacher saw."""
        require(actor, Permission.UNITS_MANAGE)
        now, day = self.ctx.clock.now(), self.ctx.clock.today()
        with self.ctx.tx.transaction():
            current = self._shown_today(problem_id, list(self._my_classes(actor)), day)
            pool = {qid: q for qid, q in self._pool(current.grade).items() if qid != current.problem.question_id}
            if not pool:
                raise ValidationFailed("There is no other approved question for this grade. Approve more in the question bank.")
            if not self.ctx.daily_problem.withdraw(current.id, now):
                raise Conflict("A student has already answered today's problem, so it stays")
            new = self._add(current.grade, day, pool)
            self.ctx.log(actor, "daily_problem.replaced", "daily_problem", new.id, grade=new.grade)
        return new

    def _shown_today(self, problem_id: str, grades: list[str], day: date) -> DailyProblem:
        for grade in grades:
            daily = self.ctx.daily_problem.on_day(grade, day)
            if daily and daily.id == problem_id:
                return daily
        raise NotFound("This is no longer today's problem. Open the page again.")

    def _grade_board(self, grade: str, mine: list[ClassSection]) -> GradeBoard:
        repo, today = self.ctx.daily_problem, self.ctx.clock.today()
        ids = [c.id for c in mine]
        daily, available = self._today(grade), len(self._pool(grade))
        past = repo.between(grade, today - timedelta(days=RECENT_DAYS), today - timedelta(days=1))
        return GradeBoard(
            grade, available, daily, self._unit(daily),
            replaceable=daily is not None and available > 1 and not repo.has_answers(daily.id),
            students=sum(self.ctx.students.count_in_class(i) for i in ids),
            mine=self._together(grade, ids, today),
            leagues=self._leagues(grade),
            recent=[PastDay(d, self._together(grade, ids, d.day)) for d in past])

    def _together(self, grade: str, class_ids: list[str], day: date) -> Tally:
        """These classes' answers on one day, added up."""
        tallies = self.ctx.daily_problem.tallies(grade, class_ids, day, day).values()
        return Tally(sum(t.answered for t in tallies), sum(t.right for t in tallies), sum(t.took_part for t in tallies))

    # -------------------------------------------------------------- student

    def for_learner(self, learner: Learner | None) -> StudentDaily | None:
        """Today's problem for a signed-in student; None when there is none for them."""
        section = self._school_class(learner)
        if section is None or not self.is_on():
            return None
        daily = self._today(section.grade)
        if daily is None:
            return None
        repo, student_id = self.ctx.daily_problem, learner.student_id
        streak = day_streak(repo.days_answered(student_id), repo.days_answered(), self.ctx.clock.today())
        return StudentDaily(daily, self._unit(daily), student_id, section.id, repo.answer_of(daily.id, student_id),
                            streak, self._leagues(section.grade))

    def answer(self, learner: Learner | None, problem_id: str, shown_choice: int) -> StudentDaily:
        """The student's one answer, to the problem they were shown; then their card with the result."""
        section = self._school_class(learner)
        if section is None:
            raise PermissionDenied("Sign in with your student ID to answer the problem of the day")
        with self.ctx.tx.transaction():
            daily = self._today(section.grade) if self.is_on() else None
            if daily is None or daily.id != problem_id:
                raise Conflict("This problem is closed now. Open your page again to see the new one.")
            order = daily.options_for(learner.student_id)
            if not 0 <= shown_choice < len(order):
                raise ValidationFailed("Choose one of the options")
            choice = order[shown_choice]
            answer = DailyAnswer(learner.student_id, choice, choice == daily.problem.answer_index, self.ctx.clock.now())
            if not self.ctx.daily_problem.answer(daily.id, answer):
                raise Conflict("You have already answered today's problem")
        return self.for_learner(learner)

    # -------------------------------------------------------------- helpers

    def _today(self, grade: str) -> DailyProblem | None:
        """The grade's problem of today, picked now if this is the first look; None without approved questions."""
        day = self.ctx.clock.today()
        found = self.ctx.daily_problem.on_day(grade, day)
        if found is not None:
            return found
        with self.ctx.tx.transaction():             # two first looks at once: the second finds the first one's pick
            return self.ctx.daily_problem.on_day(grade, day) or self._add(grade, day, self._pool(grade))

    def _add(self, grade: str, day: date, pool: dict[str, BankQuestion]) -> DailyProblem | None:
        chosen = pick(list(pool), self.ctx.daily_problem.last_used(grade), f"{grade}:{day}")
        if chosen is None:
            return None
        q = pool[chosen]
        problem = Problem(q.id, q.unit_id, q.question, tuple(q.options), q.answer_index, q.explanation)
        daily = DailyProblem(self.ctx.ids.new_id(), grade, day, problem, self.ctx.clock.now())
        self.ctx.daily_problem.add(daily)
        return daily

    def _pool(self, grade: str) -> dict[str, BankQuestion]:
        """The grade's approved questions, without hidden units and problems of contests still to come.

        The daily problem shows its answer at once, which would give away an exam.
        """
        hidden = self.ctx.learning.school_hidden_units()
        now = self.ctx.clock.now()
        secret = {p.question_id for c in self.ctx.contests.list() if c.phase(now) != Phase.ENDED for p in c.problems}
        units = [u for u in self.ctx.catalog.units() if u.grade == grade and u.id not in hidden]
        return {q.id: q for u in units for q in self.ctx.bank.list(u.id, QuestionStatus.APPROVED)
                if q.id not in secret}

    def _unit(self, daily: DailyProblem | None) -> CatalogUnit | None:
        return next((u for u in self.ctx.catalog.units() if daily and u.id == daily.problem.unit_id), None)

    def _leagues(self, grade: str) -> Leagues:
        year, today = self._year(), self.ctx.clock.today()
        if year is None:
            return Leagues([], [])
        monday, term = week_of(today), _term_on(year, today)
        entries = [ClassEntry(c.id, c.label, self.ctx.students.count_in_class(c.id), Tally())
                   for c in self.ctx.classes.list(year.id) if c.grade == grade]

        def table(low: date, high: date) -> list[LeagueRow]:
            tallies = self.ctx.daily_problem.tallies(grade, [e.class_id for e in entries], low, high)
            return league([replace(e, tally=tallies.get(e.class_id, Tally())) for e in entries])

        return Leagues(table(monday, monday + timedelta(days=6)), table(term.starts_on, term.ends_on) if term else [])

    def _my_classes(self, actor: Staff) -> dict[str, list[ClassSection]]:
        """The school classes this staff member sees, by grade; grades without a textbook here are left out."""
        year = self._year()
        if year is None:
            return {}
        visible = self.ctx.visible_class_ids(actor, year.id)
        with_book = {u.grade for u in self.ctx.catalog.units()}
        out: dict[str, list[ClassSection]] = {}
        for c in sorted(self.ctx.classes.list(year.id), key=lambda c: (grade_order(c.grade), c.name)):
            if c.grade in with_book and (visible is None or c.id in visible):
                out.setdefault(c.grade, []).append(c)
        return out

    def _school_class(self, learner: Learner | None) -> ClassSection | None:
        """The class a signed-in student is enrolled in, also when they are now using the app in a tutoring group."""
        year = self._year()
        if learner is None or not learner.student_id or year is None:
            return None
        enrollment = self.ctx.students.active_enrollment(learner.student_id, year.id)
        return self.ctx.classes.get(enrollment.class_section_id) if enrollment else None

    def _year(self) -> AcademicYear | None:
        return next((y for y in self.ctx.years.list() if y.is_current), None)


def _term_on(year: AcademicYear, day: date) -> Term | None:
    return next((t for t in year.terms if t.starts_on <= day <= t.ends_on), None)
