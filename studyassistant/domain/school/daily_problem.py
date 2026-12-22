"""Daily problem and class league: one short problem a day per grade, and a friendly table between classes.

The problem is the same for every class of a grade and stays the same all day.
A student answers once and is told at once whether it was right. Every answer
earns the class points: more for a right one, a little for trying.

Classes are ranked by points per enrolled student, so a small class can win
and it pays to bring everyone along. Nothing here names who was wrong.

Pure rules: time is passed in, nothing is stored here.
"""

from __future__ import annotations

import hashlib
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta

from .contests import Problem, option_order

RIGHT_POINTS = 3
TRY_POINTS = 1           # a wrong answer still earns a little
SATURDAY = 5             # date.weekday(); Saturday and Sunday are optional


def points(correct: bool) -> int:
    return RIGHT_POINTS if correct else TRY_POINTS


@dataclass(frozen=True)
class DailyProblem:
    """The problem of one grade on one day: a copy, so later edits to the bank do not change it."""

    id: str
    grade: str
    day: date
    problem: Problem
    picked_at: float

    def options_for(self, student_id: str) -> list[int]:
        """The student's own order of the options, the same after a reload."""
        return option_order(self.id, student_id, 0, len(self.problem.options))


@dataclass(frozen=True)
class DailyAnswer:
    student_id: str
    choice: int          # the option's place in the problem (not as shown)
    correct: bool
    at: float


def pick(question_ids: Sequence[str], last_used: Mapping[str, float], seed: str) -> str | None:
    """The next question: one never used, in an order mixed by ``seed``; then the one used longest ago.

    So no question comes back before all the others have been used.
    """
    def order(question_id: str) -> tuple[float, str]:
        return last_used.get(question_id, 0.0), hashlib.sha256(f"{seed}:{question_id}".encode()).hexdigest()

    return min(question_ids, key=order, default=None)


def day_streak(answered: Collection[date], school_days: Collection[date], today: date) -> int:
    """Days in a row this student answered, up to today.

    ``school_days`` are the days anyone at the school answered. As with the weekly
    streaks (see awards.py), a day when nobody did is a holiday and is skipped. So
    are Saturday and Sunday, though answering then still adds a day. Today only
    adds: it cannot break the streak before it is over.
    """
    days = int(today in answered)
    day = today - timedelta(days=1)
    earliest = min(answered, default=today)
    while day >= earliest:
        if day in answered:
            days += 1
        elif day.weekday() < SATURDAY and day in school_days:
            break
        day -= timedelta(days=1)
    return days


@dataclass(frozen=True)
class Tally:
    """Answers of a class over some days."""

    answered: int = 0
    right: int = 0
    took_part: int = 0       # different students

    @property
    def points(self) -> int:
        return self.right * RIGHT_POINTS + (self.answered - self.right) * TRY_POINTS


@dataclass(frozen=True)
class ClassEntry:
    class_id: str
    label: str
    students: int            # enrolled now
    tally: Tally

    @property
    def average(self) -> float:
        """Points per enrolled student, as shown: classes that look equal are equal."""
        return round(self.tally.points / self.students, 1) if self.students else 0.0


@dataclass(frozen=True)
class LeagueRow:
    rank: int
    entry: ClassEntry


def league(entries: Sequence[ClassEntry]) -> list[LeagueRow]:
    """Best average first; equal averages share a rank. Classes without students are left out."""
    ordered = sorted((e for e in entries if e.students), key=lambda e: (-e.average, e.label))
    averages = [e.average for e in ordered]
    return [LeagueRow(averages.index(e.average) + 1, e) for e in ordered]
