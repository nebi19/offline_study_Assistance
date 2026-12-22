"""Daily lesson plans: the AI writes a first draft from the textbook, the teacher edits and prints it.

A plan belongs to its author. The director and academic lead can read every
plan (they check plans in Ethiopian schools); other teachers of the class can
read it too, so a department can share. Only the author edits or deletes.
The AI work runs in the background: a new plan is "writing" until it is done.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from ...domain.errors import NotFound, PermissionDenied, ValidationFailed
from ...domain.school.entities import ClassSection, Staff
from ...domain.school.lesson_plans import LessonPlan, PlanState, Step, empty_steps, fit_minutes
from ...domain.school.roles import Permission, Role
from .context import SchoolContext, require


@dataclass(frozen=True)
class PlanInput:
    section_id: str
    period_minutes: int = 40
    lesson_on: date | None = None
    use_ai: bool = True


@dataclass(frozen=True)
class PlanEdit:
    title: str
    period_minutes: int
    lesson_on: date | None
    objectives: list[str]
    materials: list[str]
    steps: list[Step]
    assessment: list[str]
    homework: str
    notes: str


class LessonPlanService:
    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    def create(self, actor: Staff, class_id: str, data: PlanInput) -> LessonPlan:
        section = self.ctx.require_class(actor, Permission.UNITS_MANAGE, class_id)
        unit_id = data.section_id.rsplit(":s", 1)[0]
        unit = self.ctx.catalog.unit(unit_id)
        part = unit.section(data.section_id) if unit else None
        if unit is None or part is None:
            raise NotFound("Section not found")
        if unit.grade != section.grade:
            raise ValidationFailed(f"{unit.label} is for grade {unit.grade}, not {section.label}")
        now = self.ctx.clock.now()
        plan = LessonPlan(
            self.ctx.ids.new_id(), section.id, unit.id, part.id, f"{part.number} {part.title}", actor.id,
            data.period_minutes, data.lesson_on, steps=empty_steps(data.period_minutes),
            state=PlanState.WRITING if data.use_ai else PlanState.READY, created_at=now, updated_at=now)
        with self.ctx.tx.transaction():
            self.ctx.lesson_plans.save(plan)
            self.ctx.log(actor, "lesson_plan.created", "lesson_plan", plan.id, class_section_id=section.id,
                         section_id=part.id, ai=data.use_ai)
        if data.use_ai:
            self._write(plan)
        return plan

    def rewrite(self, actor: Staff, plan_id: str) -> LessonPlan:
        """Ask the AI again (after a failure, or for a fresh draft). The teacher's notes are kept."""
        plan = self._own(actor, plan_id)
        plan = plan.filled(state=PlanState.WRITING, message="", updated_at=self.ctx.clock.now())
        with self.ctx.tx.transaction():
            self.ctx.lesson_plans.save(plan)
        self._write(plan)
        return plan

    def update(self, actor: Staff, plan_id: str, edit: PlanEdit) -> LessonPlan:
        plan = self._own(actor, plan_id)
        if plan.state == PlanState.WRITING:
            raise ValidationFailed("The AI is still writing this plan. Wait a moment, then edit it.")
        plan = LessonPlan(
            plan.id, plan.class_section_id, plan.unit_id, plan.section_id, edit.title, plan.created_by,
            edit.period_minutes, edit.lesson_on, tuple(edit.objectives), tuple(edit.materials), tuple(edit.steps),
            tuple(edit.assessment), edit.homework, edit.notes, PlanState.READY, "", plan.written_by_ai,
            plan.created_at, self.ctx.clock.now())
        with self.ctx.tx.transaction():
            self.ctx.lesson_plans.save(plan)
            self.ctx.log(actor, "lesson_plan.edited", "lesson_plan", plan.id)
        return plan

    def delete(self, actor: Staff, plan_id: str) -> None:
        plan = self._own(actor, plan_id)
        with self.ctx.tx.transaction():
            self.ctx.lesson_plans.delete(plan.id)
            self.ctx.log(actor, "lesson_plan.deleted", "lesson_plan", plan.id, title=plan.title)

    def get(self, actor: Staff, plan_id: str) -> LessonPlan:
        plan = self.ctx.lesson_plans.get(plan_id)
        if plan is None or not self._may_read(actor, plan):
            raise NotFound("Lesson plan not found")
        return plan

    def list(self, actor: Staff, class_id: str | None = None, mine_only: bool = False) -> list[LessonPlan]:
        """Plans the actor may read, newest lesson first.

        For one class: every plan for it (colleagues share). Otherwise a teacher
        sees their own; the director and academic lead see everyone's.
        """
        reviewer = self._reviewer(actor)
        if not reviewer:
            require(actor, Permission.UNITS_MANAGE)
        if class_id:
            self.ctx.require_class(actor, Permission.INSIGHTS_VIEW, class_id)
            return self.ctx.lesson_plans.list(class_ids={class_id}, created_by=actor.id if mine_only else None)
        if mine_only or not reviewer:
            return self.ctx.lesson_plans.list(created_by=actor.id)
        return self.ctx.lesson_plans.list()

    def about(self, plan: LessonPlan) -> tuple[ClassSection | None, Staff | None]:
        """The plan's class and author, for showing it."""
        return self.ctx.classes.get(plan.class_section_id), self.ctx.staff.get(plan.created_by)

    # --------------------------------------------------------------- helpers

    def _write(self, plan: LessonPlan) -> None:
        def work() -> str:
            try:
                draft = self.ctx.lesson_writer.write(plan.section_id, plan.period_minutes)
                current = self.ctx.lesson_plans.get(plan.id)
                if current is None:          # deleted meanwhile
                    return ""
                done = current.filled(
                    objectives=tuple(draft.objectives[:6]), materials=tuple(draft.materials[:6]),
                    steps=fit_minutes(draft.steps, current.period_minutes), assessment=tuple(draft.assessment[:6]),
                    homework=draft.homework, state=PlanState.READY, message="", written_by_ai=True,
                    updated_at=self.ctx.clock.now())
                done = LessonPlan(**{f: getattr(done, f) for f in done.__dataclass_fields__})   # validate
            except Exception as exc:  # noqa: BLE001 - the plan must not stay "writing"
                message = getattr(exc, "message", "") or "The AI could not write this plan just now."
                current = self.ctx.lesson_plans.get(plan.id)
                if current is not None:
                    with self.ctx.tx.transaction():
                        self.ctx.lesson_plans.save(current.filled(state=PlanState.FAILED, message=message,
                                                                  updated_at=self.ctx.clock.now()))
                return message
            with self.ctx.tx.transaction():
                self.ctx.lesson_plans.save(done)
            return "written"

        self.ctx.jobs.submit("lesson_plan.write", plan.id, work)

    @staticmethod
    def _reviewer(actor: Staff) -> bool:
        return bool(actor.roles & {Role.ADMIN, Role.ACADEMIC_LEAD})

    def _may_read(self, actor: Staff, plan: LessonPlan) -> bool:
        if plan.created_by == actor.id or self._reviewer(actor):
            return True
        try:
            self.ctx.require_class(actor, Permission.INSIGHTS_VIEW, plan.class_section_id)
            return True
        except (PermissionDenied, NotFound):
            return False

    def _own(self, actor: Staff, plan_id: str) -> LessonPlan:
        plan = self.get(actor, plan_id)
        if plan.created_by != actor.id:
            raise PermissionDenied("Only the teacher who wrote this plan can change it")
        return plan
