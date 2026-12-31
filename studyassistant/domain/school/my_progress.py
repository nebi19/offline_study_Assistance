"""A student's own progress: released marks, attendance, topics, and what is new: the rules.

Marks reach a student only when their mark sheet is locked; until then a
subject shows no numbers at all, not even which tests it has.

What is new is counted per visit. A visit lasts while the student keeps coming
back to the home page within VISIT_GAP. During it, everything since the visit
before stays listed; the next visit starts from the last time the page was
open, so news that arrived after the page was read is never lost.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import date
from enum import StrEnum

from .attendance import Mark
from .entities import Subject, Term
from .gradebook import Component, total
from .learning import CatalogUnit
from .mastery import Level

VISIT_GAP = 30 * 60              # seconds away from the home page that end a visit
FIRST_LOOK_BACK = 7 * 86400      # on a student's first visit: the last week's news


# ------------------------------------------------------------------- visits

@dataclass(frozen=True)
class Visit:
    news_since: float
    opened_at: float


def open_page(last: Visit | None, now: float) -> Visit:
    """The visit after opening the home page: the same one, or a new one."""
    if last is None:
        return Visit(now - FIRST_LOOK_BACK, now)
    if now - last.opened_at <= VISIT_GAP:
        return Visit(last.news_since, now)
    return Visit(last.opened_at, now)


class NewsKind(StrEnum):
    """In the order they are listed."""

    MARKS = "marks"              # a mark sheet was locked
    ANSWER = "answer"            # the teacher answered the student's question
    NOTE = "note"                # the teacher wrote a note about the student's work
    RESULTS = "results"          # a contest the student took has ended
    WORK = "work"
    CONTEST = "contest"          # a contest was set
    BADGE = "badge"


@dataclass(frozen=True)
class News:
    kind: NewsKind
    at: float
    title: str = ""
    title_am: str = ""
    link: str = ""               # the page of the student app that shows it
    count: int = 1


def one_line_per_kind(news: Iterable[News]) -> list[News]:
    """The newest of each kind, with how many there are: a short list even after a long holiday."""
    by_kind: dict[NewsKind, News] = {}
    for n in sorted(news, key=lambda n: -n.at):
        first = by_kind.get(n.kind)
        by_kind[n.kind] = replace(first, count=first.count + 1) if first else n
    return [by_kind[kind] for kind in NewsKind if kind in by_kind]


# -------------------------------------------------------------------- marks

@dataclass(frozen=True)
class TestMark:
    name: str
    max_mark: float
    score: float | None          # None: no mark was entered


@dataclass(frozen=True)
class SubjectMarks:
    subject: Subject
    tests: tuple[TestMark, ...] | None      # None: the teacher has not finished these marks
    total: float | None = None              # out of 100; only when every test has a mark


def released(subject: Subject, plan: list[Component], scores: dict[str, float]) -> SubjectMarks:
    """A locked mark sheet, as one student sees it. ``scores`` holds only their own marks."""
    tests = tuple(TestMark(c.name, c.max_mark, scores.get(c.id)) for c in plan)
    complete = all(t.score is not None for t in tests)
    return SubjectMarks(subject, tests, total(plan, scores) if complete else None)


@dataclass(frozen=True)
class TermMarks:
    term: Term
    subjects: tuple[SubjectMarks, ...]


# --------------------------------------------------------------- attendance

@dataclass(frozen=True)
class MyAttendance:
    """A student's days this term. Notes teachers wrote are not here on purpose."""

    term: Term
    marks: tuple[tuple[date, Mark], ...]        # oldest first

    def count(self, mark: Mark) -> int:
        return sum(1 for _, m in self.marks if m == mark)

    @property
    def missed(self) -> list[tuple[date, bool]]:
        """Days absent, the newest first, and whether each was with permission."""
        return [(day, m == Mark.EXCUSED) for day, m in reversed(self.marks) if m in (Mark.ABSENT, Mark.EXCUSED)]


# ------------------------------------------------------------------- topics

class Standing(StrEnum):
    STRONG = "strong"
    GROWING = "growing"
    START = "start"              # the best units to work on next


_STANDING = {
    Level.MASTERED: Standing.STRONG,
    Level.PRACTISING: Standing.GROWING,
    Level.STARTED: Standing.GROWING,
    Level.STRUGGLING: Standing.START,
    Level.NOT_STARTED: Standing.START,
}


@dataclass(frozen=True)
class Topic:
    unit: CatalogUnit
    level: Level

    @property
    def standing(self) -> Standing:
        return _STANDING[self.level]
