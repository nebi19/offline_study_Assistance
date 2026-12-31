"""Class contests: the same problems for one or more classes, in a fixed time window.

Like a programming contest (Codeforces, LeetCode weekly contests), for maths:
each problem is a checked multiple-choice question from the question bank,
and its answer may be changed until the student hands in or the time is up.
Students are ranked by problems solved, then by time: for each solved problem,
the minutes from the start until its answer was last changed (the earlier, the
better).

A student may hand in early and cannot undo it; only the teacher can let them
continue. Nobody has to hand in: when the time is up, everything saved counts.
Until the contest has ended for everyone, only the teacher sees the standings
and what is right; because answers can change, any sign of it would let
students try the options out. When it ends, students see their result, the
right answers with the worked solutions, and may keep practising (unofficially).

In *exam mode* the rest of the student page (the AI, the textbook, quizzes)
is closed for the contest's classes until it ends.

Pure rules: time is passed in, nothing is stored here.
"""

from __future__ import annotations

import hashlib
import random
from collections import Counter
from dataclasses import dataclass, field
from enum import StrEnum

from ..errors import ValidationFailed

TITLE_LENGTH = (3, 80)
DURATION_MINUTES = (5, 180)
PROBLEM_COUNT = (3, 40)
MOCK_PROBLEM_COUNT = (10, 60)    # a mock exam covers the whole syllabus
KINDS = ("contest", "mock")
MAX_CLASSES = 12


class Phase(StrEnum):
    UPCOMING = "upcoming"
    RUNNING = "running"
    ENDED = "ended"


@dataclass(frozen=True)
class Problem:
    """A copy of a bank question, so later edits to the bank do not change a contest."""

    question_id: str
    unit_id: str
    question: str
    options: tuple[str, ...]
    answer_index: int
    explanation: str = ""


@dataclass(frozen=True)
class Contest:
    id: str
    title: str
    created_by: str
    starts_at: float
    duration_minutes: int
    exam_mode: bool
    problems: tuple[Problem, ...]
    class_ids: tuple[str, ...]
    created_at: float = 0.0
    ended_early_at: float | None = None
    kind: str = "contest"            # or "mock": a mock exam over the exam syllabus

    def __post_init__(self) -> None:
        if self.kind not in KINDS:
            raise ValidationFailed("Unknown kind of contest")
        title = " ".join((self.title or "").split())
        if not TITLE_LENGTH[0] <= len(title) <= TITLE_LENGTH[1]:
            raise ValidationFailed(f"The contest's name must be {TITLE_LENGTH[0]}-{TITLE_LENGTH[1]} characters")
        object.__setattr__(self, "title", title)
        if not DURATION_MINUTES[0] <= self.duration_minutes <= DURATION_MINUTES[1]:
            raise ValidationFailed(f"A contest lasts {DURATION_MINUTES[0]}-{DURATION_MINUTES[1]} minutes")
        low, high = MOCK_PROBLEM_COUNT if self.kind == "mock" else PROBLEM_COUNT
        if not low <= len(self.problems) <= high:
            raise ValidationFailed(f"Choose {low}-{high} problems")
        if len({p.question_id for p in self.problems}) != len(self.problems):
            raise ValidationFailed("A problem is chosen twice")
        if not 1 <= len(set(self.class_ids)) <= MAX_CLASSES:
            raise ValidationFailed(f"Choose 1-{MAX_CLASSES} classes")
        object.__setattr__(self, "class_ids", tuple(dict.fromkeys(self.class_ids)))

    @property
    def ends_at(self) -> float:
        planned = self.starts_at + self.duration_minutes * 60
        return min(planned, self.ended_early_at) if self.ended_early_at is not None else planned

    def phase(self, now: float) -> Phase:
        if now < self.starts_at and self.ended_early_at is None:
            return Phase.UPCOMING
        return Phase.RUNNING if now < self.ends_at else Phase.ENDED


def option_order(contest_id: str, student_id: str, problem_no: int, count: int = 4) -> list[int]:
    """Each student sees the options in their own order, so neighbours' screens do not match.

    The same for the same student every time (a reload does not reshuffle).
    """
    seed = hashlib.sha256(f"{contest_id}:{student_id}:{problem_no}".encode()).digest()
    order = list(range(count))
    random.Random(seed).shuffle(order)
    return order


@dataclass(frozen=True)
class Entry:
    """A student who opened the contest while it ran, and from which class."""

    student_id: str
    class_section_id: str
    finished_at: float | None = None      # when they handed in


@dataclass(frozen=True)
class Submission:
    student_id: str
    problem_no: int
    choice: int          # the option's place in the problem (not as shown)
    correct: bool
    at: float            # when this choice was made: choosing the same again does not move it
    practice: bool = False


@dataclass(frozen=True)
class Entrant:
    student_id: str
    name: str
    class_label: str


@dataclass(frozen=True)
class Standing:
    rank: int
    entrant: Entrant
    solved: int
    answered: int
    penalty_minutes: int
    solved_problems: frozenset[int] = field(default_factory=frozenset)
    wrong_problems: frozenset[int] = field(default_factory=frozenset)


def standings(contest: Contest, entrants: list[Entrant], submissions: list[Submission]) -> list[Standing]:
    """The official ranking: most solved first; equal solved, the smaller time first. Ties share a rank."""
    mine: dict[str, list[Submission]] = {}
    for s in submissions:
        if not s.practice:
            mine.setdefault(s.student_id, []).append(s)
    rows = []
    for e in entrants:
        subs = mine.get(e.student_id, [])
        right = [s for s in subs if s.correct]
        penalty = sum(max(0, int((s.at - contest.starts_at) // 60)) for s in right)
        rows.append((e, len(right), len(subs), penalty, frozenset(s.problem_no for s in right),
                     frozenset(s.problem_no for s in subs if not s.correct)))
    rows.sort(key=lambda r: (-r[1], r[3], r[0].name.lower()))
    out, rank = [], 0
    for i, (e, solved, answered, penalty, good, bad) in enumerate(rows):
        if i == 0 or (solved, penalty) != (rows[i - 1][1], rows[i - 1][3]):
            rank = i + 1
        out.append(Standing(rank, e, solved, answered, penalty, good, bad))
    return out


@dataclass(frozen=True)
class ProblemStats:
    problem_no: int
    answered: int
    correct: int
    common_wrong: int | None      # the wrong option chosen most often: a likely misconception
    common_wrong_count: int = 0

    @property
    def percent(self) -> float | None:
        return round(100 * self.correct / self.answered, 1) if self.answered else None


def problem_stats(contest: Contest, submissions: list[Submission]) -> list[ProblemStats]:
    official = [s for s in submissions if not s.practice]
    out = []
    for no in range(len(contest.problems)):
        subs = [s for s in official if s.problem_no == no]
        wrong = Counter(s.choice for s in subs if not s.correct).most_common(1)
        out.append(ProblemStats(no, len(subs), sum(s.correct for s in subs),
                                wrong[0][0] if wrong else None, wrong[0][1] if wrong else 0))
    return out
