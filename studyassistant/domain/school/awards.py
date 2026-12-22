"""Streaks and badges: small rewards that make students come back.

A streak counts school weeks in a row with practice (quizzes, exercises,
lessons finished). Lab computers are shared, so a class practises once or
twice a week: streaks count weeks, not days. A week when nobody at the school
practised (a holiday) is skipped, so holidays do not break a streak.

Badges are earned by signed-in students only (nobody else has a name to put
on a certificate). They come from what the student already did, so nothing
extra has to be recorded.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum

from .learning import CatalogUnit

CLASS_WEEK = 5           # practice actions that make a class week count
STUDENT_WEEK = 1
MASTER_PERCENT = 80      # quiz score for "unit master"
MASTER_MIN_QUESTIONS = 3
EXERCISE_MILESTONES = (10, 25, 50, 100)
WEEKS_SHOWN = 8


def week_of(day: date) -> date:
    """The Monday that starts the week."""
    return day - timedelta(days=day.weekday())


@dataclass(frozen=True)
class Streak:
    weeks: int                      # weeks in a row, up to now
    this_week: bool                 # practised enough this week already
    recent: tuple[str, ...] = ()    # the last WEEKS_SHOWN weeks, oldest first: done, missed or closed


def streak(practice: Mapping[date, int], school_practice: Mapping[date, int], today: date, needed: int) -> Streak:
    """Weeks in a row that reached ``needed`` practice actions.

    ``practice`` and ``school_practice`` count actions per day, for the class (or
    student) and for the whole school. This week only adds: it cannot break the
    streak before it is over.
    """
    def by_week(days: Mapping[date, int]) -> dict[date, int]:
        out: dict[date, int] = {}
        for day, n in days.items():
            out[week_of(day)] = out.get(week_of(day), 0) + n
        return out

    mine, school = by_week(practice), by_week(school_practice)
    this = week_of(today)
    done = lambda week: mine.get(week, 0) >= needed  # noqa: E731
    open_ = lambda week: school.get(week, 0) == 0   # noqa: E731  (nobody practised: a holiday)

    weeks = 1 if done(this) else 0
    week = this - timedelta(weeks=1)
    earliest = min(school, default=this)
    while week >= earliest:
        if done(week):
            weeks += 1
        elif not open_(week):
            break
        week -= timedelta(weeks=1)
    def state(week: date) -> str:
        return "done" if done(week) else "closed" if open_(week) and week != this else "missed"

    recent = tuple(state(this - timedelta(weeks=n)) for n in range(WEEKS_SHOWN - 1, -1, -1))
    return Streak(weeks, done(this), recent)


class BadgeKind(StrEnum):
    MASTER = "master"        # a quiz on the unit with 80% or more
    READER = "reader"        # every section of the unit finished
    SOLVER = "solver"        # textbook exercises answered right (10, 25, 50, 100)


@dataclass(frozen=True)
class Badge:
    kind: BadgeKind
    earned_at: float
    unit: CatalogUnit | None = None
    count: int = 0           # for SOLVER

    @property
    def key(self) -> str:
        return f"{self.kind}:{self.unit.id if self.unit else self.count}"


@dataclass(frozen=True)
class QuizScore:
    unit_id: str
    score: int
    total: int
    at: float


def badges(units: Iterable[CatalogUnit], quizzes: Iterable[QuizScore], sections_done: Mapping[str, float],
           right_answers: Iterable[float]) -> list[Badge]:
    """A student's badges, newest first.

    ``sections_done`` maps section ids to when they were finished, and
    ``right_answers`` holds when each exercise was first answered right.
    """
    units = list(units)
    out: list[Badge] = []
    by_unit = {u.id: u for u in units}
    best: dict[str, float] = {}
    for q in quizzes:
        if q.unit_id in by_unit and q.total >= MASTER_MIN_QUESTIONS and 100 * q.score >= MASTER_PERCENT * q.total:
            best[q.unit_id] = min(best.get(q.unit_id, q.at), q.at)
    out += [Badge(BadgeKind.MASTER, at, by_unit[unit_id]) for unit_id, at in best.items()]
    for unit in units:
        times = [sections_done.get(s.id) for s in unit.sections]
        if unit.sections and all(t is not None for t in times):
            out.append(Badge(BadgeKind.READER, max(times), unit))  # type: ignore[arg-type]
    right = sorted(right_answers)
    out += [Badge(BadgeKind.SOLVER, right[n - 1], count=n) for n in EXERCISE_MILESTONES if len(right) >= n]
    return sorted(out, key=lambda b: -b.earned_at)
