"""This week at the school: a one-page summary for the director, compared with last week.

Directors share it with the woreda office and at staff meetings, so it leads
with what went well (streaks, badges, live quizzes) and ends with what needs
attention.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from ...domain.school.awards import CLASS_WEEK, Streak, streak, week_of
from ...domain.school.entities import ClassSection, Staff, grade_order
from ...domain.school.insights import MIN_ANSWERS, Tally
from ...domain.school.learning import CatalogUnit
from ...domain.school.roles import Permission

from ..ports import ClassTotals
from .awards import LOOK_BACK, AwardsService
from .context import SchoolContext, require


@dataclass(frozen=True)
class Week:
    active_students: int = 0
    quizzes: int = 0
    quiz_average: float | None = None
    exercises: int = 0
    questions: int = 0


@dataclass(frozen=True)
class ClassWeek:
    section: ClassSection
    this_week: ClassTotals
    streak: Streak
    badges: int                # earned this week


@dataclass(frozen=True)
class Highlights:
    starts: float              # Monday 00:00 of this week
    this_week: Week
    last_week: Week
    classes: tuple[ClassWeek, ...]
    live_quizzes: int
    live_players: int
    hardest: tuple[CatalogUnit, Tally] | None


class HighlightsService:
    def __init__(self, ctx: SchoolContext, awards: AwardsService) -> None:
        self.ctx = ctx
        self.awards = awards

    def this_week(self, actor: Staff) -> Highlights:
        require(actor, Permission.OVERVIEW_VIEW)
        today, now = self.ctx.clock.today(), self.ctx.clock.now()
        monday = datetime.combine(week_of(today), datetime.min.time()).timestamp()
        last_monday = monday - 7 * 86400
        year = next((y for y in self.ctx.years.list() if y.is_current), None)
        classes = sorted(self.ctx.classes.list(year.id), key=lambda c: (grade_order(c.grade), c.name)) if year else []
        now_totals = self.ctx.activity.class_totals(monday, now + 1)
        before = self.ctx.activity.class_totals(last_monday, monday)
        school = self.ctx.activity.practice_days(now - LOOK_BACK, now + 1)
        rows = []
        for c in classes:
            practice = self.ctx.activity.practice_days(now - LOOK_BACK, now + 1, c.id)
            earned = sum(1 for badges in self.awards.badges_by_student(c.id).values() for b in badges if b.earned_at >= monday)
            rows.append(ClassWeek(c, now_totals.get(c.id, ClassTotals()), streak(practice, school, today, CLASS_WEEK), earned))
        live = [e for e in self.ctx.audit.recent(500) if e.action == "live_quiz.finished" and e.at >= monday]
        tallies = self.ctx.activity.unit_tallies(monday, now + 1, [c.id for c in classes])
        judged = [(u, tallies[u.id]) for u in self.ctx.catalog.units()
                  if u.id in tallies and tallies[u.id].checked >= MIN_ANSWERS and tallies[u.id].score is not None]
        hardest = min(judged, key=lambda x: x[1].score) if judged else None
        return Highlights(monday, _week(now_totals, classes), _week(before, classes), tuple(rows), len(live),
                          sum(int(e.details.get("players") or 0) for e in live), hardest)


def _week(totals: dict[str, ClassTotals], classes: list[ClassSection]) -> Week:
    found = [totals[c.id] for c in classes if c.id in totals]
    quizzes = sum(t.quizzes for t in found)
    weighted = sum((t.quiz_average or 0) * t.quizzes for t in found)
    return Week(sum(t.active_students for t in found), quizzes, round(weighted / quizzes, 1) if quizzes else None,
                sum(t.exercises for t in found), sum(t.questions for t in found))


__all__ = ["ClassWeek", "Highlights", "HighlightsService", "Week"]
