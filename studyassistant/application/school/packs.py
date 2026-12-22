"""Sharing packs: save approved questions and lesson plans to a file, open one from another school.

The file is never kept here. The page sends it once to see what is in it, and
again with the teacher's choices to import them. Imported questions wait for
approval like any other; imported plans become the teacher's own copies.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ...domain.errors import NotFound, ValidationFailed
from ...domain.school.entities import ClassSection, Staff
from ...domain.school.learning import CatalogUnit
from ...domain.school.lesson_plans import LessonPlan, PlanState, empty_steps
from ...domain.school.packs import Pack, PackPlan, PackQuestion, PackUnit, file_name, write_pack
from ...domain.school.question_bank import BankQuestion, CheckedBy, QuestionStatus
from ...domain.school.roles import Permission
from .context import SchoolContext, require

SAMPLES = 3         # questions shown per unit before importing


@dataclass(frozen=True)
class PackRequest:
    name: str
    note: str = ""
    units: dict[str, list[str] | None] = field(default_factory=dict)  # question ids per unit; None: all approved
    plan_ids: list[str] = field(default_factory=list)
    show_author: bool = False
    show_school: bool = False


@dataclass(frozen=True)
class UnitPreview:
    unit: CatalogUnit
    new: int
    already_here: int
    unusable: int
    samples: list[BankQuestion]


@dataclass(frozen=True)
class PlanPreview:
    number: int                    # its place in the pack, to choose it
    plan: PackPlan
    unit: CatalogUnit | None       # None: this textbook section is not on this computer
    usable: bool
    already_mine: bool


@dataclass(frozen=True)
class PackPreview:
    pack: Pack
    units: list[UnitPreview]
    plans: list[PlanPreview]
    unknown_units: list[tuple[str, int]]              # name, questions
    different_titles: list[tuple[CatalogUnit, PackUnit]]


@dataclass(frozen=True)
class PackChoice:
    unit_ids: list[str]
    plan_numbers: list[int]
    class_ids: list[str]           # where the plans go: one class for each grade


@dataclass(frozen=True)
class ImportReport:
    questions: int
    plans: int
    duplicates: int
    unusable: int


class PackService:
    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    # ---------------------------------------------------------------- making

    def make(self, actor: Staff, request: PackRequest) -> tuple[str, bytes]:
        """The file's name and contents."""
        require(actor, Permission.UNITS_MANAGE)
        questions = [q for unit_id, ids in request.units.items() for q in self._approved(unit_id, ids)]
        plans = self._own_plans(actor, request.plan_ids)
        used = {x.unit_id for x in (*questions, *plans)}
        school = self.ctx.schools.get() if request.show_school else None
        pack = Pack(
            name=request.name, note=request.note, author=actor.full_name if request.show_author else "",
            school=school.name_en if school else "",
            units=tuple(PackUnit(u.id, u.grade, u.number, u.title) for u in self.ctx.catalog.units() if u.id in used),
            questions=tuple(questions), plans=tuple(plans))
        raw = write_pack(pack)
        self.ctx.log(actor, "pack.made", "pack", name=pack.name, questions=len(questions), plans=len(plans))
        return file_name(pack.name), raw

    def _approved(self, unit_id: str, ids: list[str] | None) -> list[PackQuestion]:
        if self.ctx.catalog.unit(unit_id) is None:
            raise NotFound("Unit not found")
        approved = self.ctx.bank.list(unit_id, QuestionStatus.APPROVED)
        if ids is not None:
            if set(ids) - {q.id for q in approved}:
                raise ValidationFailed("Some of these questions are no longer approved. Open this page again and choose.")
            approved = [q for q in approved if q.id in ids]
        return [PackQuestion.of(q) for q in approved]

    def _own_plans(self, actor: Staff, ids: list[str]) -> list[PackPlan]:
        mine = {p.id: p for p in self.ctx.lesson_plans.list(created_by=actor.id) if p.state == PlanState.READY}
        if set(ids) - mine.keys():
            raise ValidationFailed("You can share only finished lesson plans that you wrote")
        return [PackPlan.of(mine[i]) for i in dict.fromkeys(ids)]

    # --------------------------------------------------------------- opening

    def preview(self, actor: Staff, pack: Pack) -> PackPreview:
        """What a pack holds and what of it is new here. Nothing is saved."""
        require(actor, Permission.UNITS_MANAGE)
        named = {u.id: u for u in pack.units}
        by_unit = _by_unit(pack)
        units, unknown = [], []
        for unit_id, questions in by_unit.items():
            unit = self.ctx.catalog.unit(unit_id)
            if unit is None:
                unknown.append((_name(named, unit_id), len(questions)))
            else:
                units.append(self._unit_preview(actor, pack, unit, questions))
        mine = {PackPlan.of(p) for p in self.ctx.lesson_plans.list(created_by=actor.id)}
        plans = [self._plan_preview(actor, n, p, mine) for n, p in enumerate(pack.plans)]
        used = by_unit.keys() | {p.unit_id for p in pack.plans}
        both = [(self.ctx.catalog.unit(u.id), u) for u in pack.units if u.id in used]
        return PackPreview(pack, units, plans, unknown,
                           [(here, there) for here, there in both if here and _differs(here, there)])

    def _unit_preview(self, actor: Staff, pack: Pack, unit: CatalogUnit, questions: list[PackQuestion]) -> UnitPreview:
        usable = [q for q in (self._question(actor, pack, unit, x) for x in questions) if q]
        here = {q.key for q in self.ctx.bank.list(unit.id)}
        new = {q.key: q for q in reversed(usable) if q.key not in here}     # the first of two equal ones wins, as on import
        samples = [q for q in usable if new.get(q.key) is q] or usable
        return UnitPreview(unit, len(new), len(usable) - len(new), len(questions) - len(usable), samples[:SAMPLES])

    def _plan_preview(self, actor: Staff, number: int, plan: PackPlan, mine: set[PackPlan]) -> PlanPreview:
        built = self._plan(actor, plan, "")
        unit = self.ctx.catalog.unit(plan.unit_id)
        return PlanPreview(number, plan, unit if unit and unit.section(plan.section_id) else None,
                           built is not None, built is not None and PackPlan.of(built) in mine)

    def import_(self, actor: Staff, pack: Pack, choice: PackChoice) -> ImportReport:
        """Add what the teacher ticked: all of it, or nothing if something goes wrong."""
        require(actor, Permission.UNITS_MANAGE)
        by_unit = _by_unit(pack)
        if set(choice.unit_ids) - by_unit.keys() or any(not 0 <= n < len(pack.plans) for n in choice.plan_numbers):
            raise ValidationFailed("That is not in this pack. Open the file again.")
        if not choice.unit_ids and not choice.plan_numbers:
            raise ValidationFailed("Choose at least one unit or lesson plan")
        classes = self._classes(actor, choice.class_ids)
        now = self.ctx.clock.now()
        questions = plans = duplicates = unusable = 0
        with self.ctx.tx.transaction():
            for unit_id in dict.fromkeys(choice.unit_ids):
                unit = self.ctx.catalog.unit(unit_id)
                for raw in by_unit[unit_id]:
                    question = self._question(actor, pack, unit, raw) if unit else None
                    if question is None:
                        unusable += 1
                    elif self.ctx.bank.add(question, now):
                        questions += 1
                    else:
                        duplicates += 1
            for number in dict.fromkeys(choice.plan_numbers):
                plan = self._plan(actor, pack.plans[number], self._class_for(pack.plans[number], classes))
                if plan is None:
                    unusable += 1
                elif self._has_plan(actor, plan):
                    duplicates += 1
                else:
                    self.ctx.lesson_plans.save(plan)
                    plans += 1
            self.ctx.log(actor, "pack.imported", "pack", name=pack.name, questions=questions, plans=plans,
                         duplicates=duplicates, unusable=unusable)
        return ImportReport(questions, plans, duplicates, unusable)

    # --------------------------------------------------------------- helpers

    def _question(self, actor: Staff, pack: Pack, unit: CatalogUnit, q: PackQuestion) -> BankQuestion | None:
        """The question as a draft of this school, or None if it is not a proper question.

        How the other school checked the answer is not something a file can
        prove, so it counts as written by a teacher.
        """
        section = unit.section(q.section_id) if q.section_id else None
        source = {"unit": unit.label, "section": f"{section.number} {section.title}" if section else unit.label,
                  "grade": unit.grade, "pack": pack.name}
        if q.page:
            source["page"] = q.page
        try:
            return BankQuestion(
                id=self.ctx.ids.new_id(), unit_id=unit.id, question=q.question, options=q.options,
                answer_index=q.answer_index, explanation=q.explanation, section_id=section.id if section else None,
                source=source, status=QuestionStatus.DRAFT, checked_by=CheckedBy.TEACHER, created_by=actor.id)
        except ValidationFailed:
            return None

    def _plan(self, actor: Staff, p: PackPlan, class_id: str) -> LessonPlan | None:
        """The teacher's own copy, or None if its section is not in our textbook or it is not a proper plan."""
        unit = self.ctx.catalog.unit(p.unit_id)
        if unit is None or unit.section(p.section_id) is None:
            return None
        now = self.ctx.clock.now()
        try:
            return LessonPlan(
                self.ctx.ids.new_id(), class_id, unit.id, p.section_id, p.title, actor.id, p.period_minutes,
                objectives=p.objectives, materials=p.materials, steps=p.steps or empty_steps(p.period_minutes),
                assessment=p.assessment, homework=p.homework, written_by_ai=p.written_by_ai, created_at=now, updated_at=now)
        except ValidationFailed:
            return None

    def _classes(self, actor: Staff, class_ids: list[str]) -> dict[str, ClassSection]:
        """The chosen class of each grade."""
        classes = [self.ctx.require_class(actor, Permission.UNITS_MANAGE, i) for i in dict.fromkeys(class_ids)]
        by_grade = {c.grade: c for c in classes}
        if len(by_grade) != len(classes):
            raise ValidationFailed("Choose one class for each grade")
        return by_grade

    def _class_for(self, plan: PackPlan, classes: dict[str, ClassSection]) -> str:
        unit = self.ctx.catalog.unit(plan.unit_id)
        if unit is None:
            return ""       # the plan is left out anyway
        if unit.grade not in classes:
            raise ValidationFailed(f"Choose a Grade {unit.grade} class for the lesson plans")
        return classes[unit.grade].id

    def _has_plan(self, actor: Staff, plan: LessonPlan) -> bool:
        there = self.ctx.lesson_plans.list(class_ids={plan.class_section_id}, created_by=actor.id)
        return any(PackPlan.of(p) == PackPlan.of(plan) for p in there)


def _by_unit(pack: Pack) -> dict[str, list[PackQuestion]]:
    out: dict[str, list[PackQuestion]] = {}
    for q in pack.questions:
        out.setdefault(q.unit_id, []).append(q)
    return out


def _name(named: dict[str, PackUnit], unit_id: str) -> str:
    unit = named.get(unit_id)
    return f"Grade {unit.grade}, {unit.label}" if unit else unit_id


def _differs(here: CatalogUnit, there: PackUnit) -> bool:
    def plain(u: CatalogUnit | PackUnit) -> tuple[str, str]:
        return u.grade, " ".join(u.label.casefold().split())

    return plain(here) != plain(there)
