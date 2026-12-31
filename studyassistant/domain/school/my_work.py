"""A student's own work: to do, overdue, done, and looking back at it: the rules.

Work a teacher set is to do until it is done; after its last day it is overdue,
and can still be done. Everything the student did, for a teacher or on their
own, is history: one entry for a quiz attempt, a contest, a lesson read, a
problem of the day, an answered question, and for the exercises of one lesson
section on one day.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum

from ..calendar import EthiopianDate
from .awards import week_of
from .learning import CatalogUnit, Exercise

NOT_ANSWERED = -1       # a quiz question left empty (None: from before choices were saved)


class Kind(StrEnum):
    READING = "reading"
    QUIZ = "quiz"
    EXERCISES = "exercises"
    CONTEST = "contest"
    MOCK = "mock"
    LIVE = "live"
    DAILY = "daily"
    QUESTION = "question"


# What the filter of the history offers, and the kinds behind each choice.
FILTERS: dict[str, frozenset[Kind]] = {
    "quiz": frozenset({Kind.QUIZ}),
    "exercises": frozenset({Kind.EXERCISES}),
    "contest": frozenset({Kind.CONTEST, Kind.MOCK}),
    "live": frozenset({Kind.LIVE}),
    "reading": frozenset({Kind.READING}),
    "daily": frozenset({Kind.DAILY}),
    "question": frozenset({Kind.QUESTION}),
}


class Status(StrEnum):
    TODO = "todo"
    STARTED = "started"         # some of the exercises are done
    OVERDUE = "overdue"
    UPCOMING = "upcoming"       # a contest that has not started
    RUNNING = "running"
    DONE = "done"
    NOT_TAKEN = "not_taken"     # a contest that ended without this student


@dataclass(frozen=True)
class Score:
    right: int
    total: int


@dataclass(frozen=True)
class WorkItem:
    kind: Kind
    id: str
    title: str
    status: Status
    from_teacher: bool = True
    note: str = ""
    unit: CatalogUnit | None = None
    class_id: str | None = None
    due: date | None = None                 # the last day; for a contest, its day
    at: float | None = None                 # when it was done; for a contest to come, its start
    score: Score | None = None
    tried: Score | None = None              # exercises: how many of the set were tried
    set_by_teacher: bool = False            # a piece of class work, opened by its own id
    open: bool = True                       # False: the student cannot open it now (a hidden unit)


def is_overdue(due: date | None, today: date) -> bool:
    return due is not None and due < today


def by_due(items: Sequence[WorkItem]) -> list[WorkItem]:
    """A running contest first, then the nearest day; work without a day last."""
    return sorted(items, key=lambda i: (i.status != Status.RUNNING, i.due or date.max, i.at or 0.0))


def period(day: date, today: date) -> str:
    """The heading of a day in the history: "today", "week", or the Ethiopian month as YYYY-MM."""
    if day >= today:
        return "today"
    if day >= week_of(today):
        return "week"
    return EthiopianDate.from_gregorian(day).iso()[:7]


# ------------------------------------------------------------ looking back


@dataclass(frozen=True)
class QuizAttempt:
    id: int
    unit_id: str
    at: float
    score: Score
    assignment_id: str | None
    class_id: str | None


@dataclass(frozen=True)
class QuizAnswer:
    question: str
    options: tuple[str, ...]
    right: int
    explanation: str
    source: dict = field(default_factory=dict)
    correct: bool | None = None         # None: from before results were kept per question
    chosen: int | None = None           # None: not saved; NOT_ANSWERED: left empty


@dataclass(frozen=True)
class ExerciseTry:
    """One checked answer to a textbook exercise."""

    key: str
    unit_id: str
    section_id: str | None
    class_id: str | None
    at: float
    correct: bool | None                # None: an answer in words, which the app does not mark
    exercise: Exercise | None = None    # None: its text was not saved
    saved: bool = False                 # the answer and the check below were saved
    text: str = ""
    choice: int | None = None
    right_text: str = ""
    right_choice: int | None = None
    explanation: str = ""
    checked_by: str = ""                # calculator | teacher | model


@dataclass(frozen=True)
class ExerciseResult:
    """All tries of one exercise on one day, as one line to look back at."""

    shown: ExerciseTry                  # the last right try, or else the last one
    tries: int
    correct: bool | None
    exercise: Exercise | None


def by_exercise(tries: Sequence[ExerciseTry]) -> list[ExerciseResult]:
    """In the order they were first tried. An exercise answered right once counts as right."""
    groups: dict[str, list[ExerciseTry]] = {}
    for t in sorted(tries, key=lambda t: t.at):
        groups.setdefault(t.key, []).append(t)
    results = []
    for group in groups.values():
        right = [t for t in group if t.correct]
        marked = [t for t in group if t.correct is not None]
        correct = True if right else False if marked else None
        text = next((t.exercise for t in reversed(group) if t.exercise), None)
        results.append(ExerciseResult((right or marked or group)[-1], len(group), correct, text))
    return results


def exercise_score(results: Sequence[ExerciseResult]) -> Score | None:
    """Right answers of those the app could mark; None when it could mark none."""
    marked = [r for r in results if r.correct is not None]
    return Score(sum(bool(r.correct) for r in marked), len(marked)) if marked else None


@dataclass(frozen=True)
class ContestResult:
    """A contest the student opened while it ran."""

    contest_id: str
    entered_at: float
    right: int
