"""Streaks and badges for the student page, and badges and certificates for teachers."""

from __future__ import annotations

from dataclasses import dataclass

from ...domain.school.awards import (
    CLASS_WEEK,
    STUDENT_WEEK,
    Badge,
    QuizScore,
    Streak,
    badges,
    streak,
)
from ...domain.school.entities import ClassSection, Staff, StudentMode
from ...domain.school.roles import Permission
from ...domain.school.students import EnrolledStudent
from .context import SchoolContext
from .students import Learner

LOOK_BACK = 2 * 365 * 86400  # streaks longer than two years are not looked for


@dataclass(frozen=True)
class StudentAwards:
    section: ClassSection
    class_streak: Streak
    streak: Streak | None = None        # signed-in students only
    badges: tuple[Badge, ...] = ()


@dataclass(frozen=True)
class StudentRow:
    enrolled: EnrolledStudent
    streak: Streak
    badges: tuple[Badge, ...]


@dataclass(frozen=True)
class ClassAwards:
    section: ClassSection
    streak: Streak
    signed_in: bool                      # badges need PIN sign-in
    students: tuple[StudentRow, ...]


class AwardsService:
    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    def for_learner(self, learner: Learner) -> StudentAwards:
        section = self.ctx.class_section(learner.class_section_id)
        school = self._practice()
        class_streak = streak(self._practice(class_id=section.id), school, self.ctx.clock.today(), CLASS_WEEK)
        if not learner.student_id:
            return StudentAwards(section, class_streak)
        mine = streak(self._practice(student_id=learner.student_id), school, self.ctx.clock.today(), STUDENT_WEEK)
        return StudentAwards(section, class_streak, mine, tuple(self.badges_by_student(section.id, learner.student_id)[learner.student_id]))

    def for_class(self, actor: Staff, class_id: str) -> ClassAwards:
        section = self.ctx.require_class(actor, Permission.INSIGHTS_VIEW, class_id)
        today, school = self.ctx.clock.today(), self._practice()
        school_row = self.ctx.schools.get()
        signed_in = bool(school_row and school_row.student_mode == StudentMode.SIGNED_IN)
        earned = self.badges_by_student(section.id)
        now = self.ctx.clock.now()
        days = self.ctx.activity.practice_days_by_student(now - LOOK_BACK, now + 1, section.id)
        rows = tuple(
            StudentRow(e, streak(days.get(e.student.id, {}), school, today, STUDENT_WEEK), tuple(earned.get(e.student.id, ())))
            for e in self.ctx.students.in_class(section.id))
        return ClassAwards(section, streak(self._practice(class_id=section.id), school, today, CLASS_WEEK), signed_in, rows)

    # ---------------------------------------------------------------- helpers

    def _practice(self, class_id: str | None = None, student_id: str | None = None):
        now = self.ctx.clock.now()
        return self.ctx.activity.practice_days(now - LOOK_BACK, now + 1, class_id, student_id)

    def badges_by_student(self, class_id: str, student_id: str | None = None) -> dict[str, list[Badge]]:
        """Badges per student of the class (or of one student)."""
        units = self.ctx.catalog.units()
        quizzes: dict[str, list[QuizScore]] = {}
        for q in self.ctx.learning.quiz_results(class_id, student_id):
            if q.student_id:
                quizzes.setdefault(q.student_id, []).append(QuizScore(q.unit_id, q.score, q.total, q.submitted_at))
        sections: dict[str, dict[str, float]] = {}
        for (sid, section_id), at in self.ctx.learning.completed_sections(class_id, student_id).items():
            sections.setdefault(sid, {})[section_id] = at
        right: dict[str, list[float]] = {}
        for (sid, _), result in self.ctx.learning.exercise_results(class_id, student_id).items():
            if result.right:
                right.setdefault(sid, []).append(result.at)
        students = {student_id} if student_id else set(quizzes) | set(sections) | set(right)
        return {sid: badges(units, quizzes.get(sid, ()), sections.get(sid, {}), right.get(sid, ())) for sid in students}
