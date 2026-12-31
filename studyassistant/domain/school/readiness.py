"""Exam readiness: how ready a student is for the end-of-Grade-8 exam.

The exam covers the units of several grades (``EXAM_GRADES``), so readiness
pools a student's evidence from every class they have been in, last year's
included (see application/school/readiness.py). Two numbers matter:

- coverage: the share of exam units with at least MIN_ANSWERS answers
- score: the mean accuracy over those units (each unit counts the same, so a
  student who only practises one easy unit does not look ready)

The verdict needs both: little coverage means we cannot tell yet. The
thresholds are this app's own, not the ministry's pass mark.

Mock exams (contests of kind "mock") are reported beside the score; their
answers already count as contest evidence in each unit.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .mastery import MIN_ANSWERS, Evidence

EXAM_GRADES = ("7", "8")
EXAM_GRADE = "8"                     # the class that sits the exam
COVERAGE_NEEDED = 0.6                # of exam units, before a verdict is given
READY_FROM = 0.75
ALMOST_FROM = 0.5
WEAKEST_SHOWN = 3


class Verdict(StrEnum):
    TOO_LITTLE = "too_little"        # not enough practice yet to tell
    NOT_YET = "not_yet"
    ALMOST = "almost"
    READY = "ready"


@dataclass(frozen=True)
class UnitEvidence:
    unit_id: str
    evidence: Evidence

    @property
    def counted(self) -> bool:
        return self.evidence.answered >= MIN_ANSWERS


@dataclass(frozen=True)
class MockResult:
    contest_id: str
    title: str
    ended_at: float
    right: int
    total: int

    @property
    def percent(self) -> int:
        return round(100 * self.right / self.total) if self.total else 0


@dataclass(frozen=True)
class Readiness:
    units: tuple[UnitEvidence, ...]          # every exam unit, in syllabus order
    mocks: tuple[MockResult, ...] = ()       # newest first

    @property
    def counted(self) -> list[UnitEvidence]:
        return [u for u in self.units if u.counted]

    @property
    def coverage(self) -> float:
        return len(self.counted) / len(self.units) if self.units else 0.0

    @property
    def score(self) -> float | None:
        counted = self.counted
        if not counted:
            return None
        return sum(u.evidence.accuracy for u in counted) / len(counted)

    @property
    def verdict(self) -> Verdict:
        score = self.score
        if score is None or self.coverage < COVERAGE_NEEDED:
            return Verdict.TOO_LITTLE
        if score >= READY_FROM:
            return Verdict.READY
        if score >= ALMOST_FROM:
            return Verdict.ALMOST
        return Verdict.NOT_YET

    def to_work_on(self, limit: int = WEAKEST_SHOWN) -> list[str]:
        """Unit ids to work on next: the weakest practised units, then units never practised."""
        weak = sorted((u for u in self.counted if u.evidence.accuracy < READY_FROM),
                      key=lambda u: (u.evidence.accuracy, -u.evidence.answered))
        untouched = [u for u in self.units if not u.counted]
        return [u.unit_id for u in (weak + untouched)[:limit]]

    @property
    def latest_mock(self) -> MockResult | None:
        return self.mocks[0] if self.mocks else None

