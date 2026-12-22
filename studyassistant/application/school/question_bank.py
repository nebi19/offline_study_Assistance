"""The question bank: write quiz questions ahead of time, review them, use them at once.

The AI model is slow on a school computer (a quiz takes minutes). So questions
are written in the background, checked (calculator or blind answer), and
reviewed by an academic lead. Quizzes are then built from approved questions
instantly, and every question a student sees has been read by a person.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, replace

from ...domain.errors import Conflict, NotFound, PermissionDenied, ValidationFailed
from ...domain.school.entities import Staff
from ...domain.school.learning import CatalogUnit
from ...domain.school.question_bank import (
    BANK_QUIZ_SIZE,
    MIN_BANK_QUIZ,
    PACK_FORMAT,
    PACK_VERSION,
    pack_entry,
    pack_questions,
    BankQuestion,
    CheckedBy,
    QuestionStatus,
)
from ...domain.school.roles import Permission
from ..ports import Job
from .context import SchoolContext, require

MAX_GENERATE = 10

# Writing ahead: small batches while nobody uses the app, until each unit has a small stock.
QUIET_SECONDS = 30 * 60
STOCK = 10                # approved plus waiting for review
BATCH = 3                 # a few minutes of the AI's time, so arriving students wait little
RETRY_SECONDS = 24 * 3600  # after a batch that brought nothing new
_SWITCH = "write_ahead"


@dataclass(frozen=True)
class QuestionInput:
    question: str
    options: list[str]
    answer_index: int
    explanation: str = ""
    section_id: str | None = None


@dataclass(frozen=True)
class PackReport:
    added: int
    duplicates: int
    unknown_units: int     # units this computer does not have
    unusable: int
    approved: bool


@dataclass(frozen=True)
class BankUnit:
    unit: CatalogUnit
    counts: dict[str, int]  # by status

    @property
    def ready(self) -> bool:
        return self.counts.get(QuestionStatus.APPROVED, 0) >= MIN_BANK_QUIZ


class QuestionBankService:
    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    # ---------------------------------------------------------------- reading

    def units(self, actor: Staff) -> list[BankUnit]:
        self._may_read(actor)
        counts = self.ctx.bank.counts()
        return [BankUnit(u, counts.get(u.id, {})) for u in self.ctx.catalog.units()]

    def questions(self, actor: Staff, unit_id: str, status: str | None = None) -> tuple[CatalogUnit, list[BankQuestion]]:
        self._may_read(actor)
        unit = self._unit(unit_id)
        wanted = QuestionStatus(status) if status else None
        return unit, self.ctx.bank.list(unit.id, wanted)

    def approved_count(self, unit_id: str) -> int:
        return self.ctx.bank.counts().get(unit_id, {}).get(QuestionStatus.APPROVED, 0)

    def jobs(self, actor: Staff) -> list[Job]:
        self._may_read(actor)
        return self.ctx.jobs.jobs()

    # ------------------------------------------------------------- generating

    def generate(self, actor: Staff, unit_id: str, count: int = 5) -> Job:
        """Ask the AI for new draft questions; the work runs in the background."""
        self._may_write(actor)
        unit = self._unit(unit_id)
        if not 1 <= count <= MAX_GENERATE:
            raise ValidationFailed(f"Ask for 1 to {MAX_GENERATE} questions at a time")
        running = [j for j in self.ctx.jobs.jobs() if j.kind == "question_bank.generate"
                   and j.target == unit.id and j.state in ("queued", "running")]
        if running:
            return running[0]
        self.ctx.log(actor, "question_bank.generate", "unit", unit.id, count=count)
        return self.ctx.jobs.submit("question_bank.generate", unit.id, lambda: self._generate(unit, count)[1])

    def writes_ahead(self) -> bool:
        return self.ctx.state.get(_SWITCH) != "off"

    def set_write_ahead(self, actor: Staff, on: bool) -> None:
        require(actor, Permission.QUESTION_BANK_APPROVE)
        with self.ctx.tx.transaction():
            self.ctx.state.set(_SWITCH, "on" if on else "off", self.ctx.clock.now())
            self.ctx.log(actor, "question_bank.write_ahead", on=on)

    def write_ahead(self, quiet_seconds: float) -> Job | None:
        """Start one small batch of drafts if nobody is using the app and a unit needs them.

        Called regularly. Lab computers are often off at night, so it goes by quiet
        time and not by the clock. Every question still waits for a reviewer.
        """
        if quiet_seconds < QUIET_SECONDS or not self.writes_ahead():
            return None
        if any(j.state in ("queued", "running") for j in self.ctx.jobs.jobs()):
            return None
        unit = self._unit_in_need()
        if unit is None:
            return None
        self.ctx.state.set(_tried(unit), str(self.ctx.clock.now()), self.ctx.clock.now())

        def work() -> str:
            added, message = self._generate(unit, BATCH)
            if added:
                self.ctx.state.set(_tried(unit), "0", self.ctx.clock.now())
            return message

        return self.ctx.jobs.submit("question_bank.generate", unit.id, work)

    def _unit_in_need(self) -> CatalogUnit | None:
        """The unit with the fewest questions, among the grades that have classes this year."""
        year = next((y for y in self.ctx.years.list() if y.is_current), None)
        grades = {c.grade for c in self.ctx.classes.list(year.id)} if year else set()
        counts, now = self.ctx.bank.counts(), self.ctx.clock.now()

        def stock(u: CatalogUnit) -> int:
            have = counts.get(u.id, {})
            return have.get(QuestionStatus.APPROVED, 0) + have.get(QuestionStatus.DRAFT, 0)

        needy = [u for u in self.ctx.catalog.units() if u.grade in grades and stock(u) < STOCK
                 and now - float(self.ctx.state.get(_tried(u)) or 0) > RETRY_SECONDS]
        return min(needy, key=lambda u: (stock(u), u.number, u.grade), default=None)

    def _generate(self, unit: CatalogUnit, count: int) -> tuple[int, str]:
        written = self.ctx.generator.generate(unit.id, count)  # slow: outside any transaction
        added = skipped = 0
        with self.ctx.tx.transaction():
            for raw in written:
                try:
                    question = BankQuestion(
                        id=self.ctx.ids.new_id(), unit_id=unit.id, question=raw["question"],
                        options=tuple(raw["options"]), answer_index=int(raw["answer_index"]),
                        explanation=raw.get("explanation", ""), section_id=raw.get("section_id"),
                        source=_public_source(raw.get("source") or {}),
                        checked_by=CheckedBy(raw.get("checked_by", "model")),
                    )
                except (ValidationFailed, KeyError, TypeError, ValueError):
                    skipped += 1
                    continue
                if self.ctx.bank.add(question, self.ctx.clock.now()):
                    added += 1
                else:
                    skipped += 1
        message = f"{added} new question{'s' if added != 1 else ''} to review"
        return added, message + (f" ({skipped} already in the bank or unusable)" if skipped else "")

    # ---------------------------------------------------------------- editing

    def add(self, actor: Staff, unit_id: str, data: QuestionInput) -> BankQuestion:
        self._may_write(actor)
        unit = self._unit(unit_id)
        with self.ctx.tx.transaction():
            question = BankQuestion(
                id=self.ctx.ids.new_id(), unit_id=unit.id, question=data.question, options=tuple(data.options),
                answer_index=data.answer_index, explanation=data.explanation,
                section_id=self._section(unit, data.section_id), source=_teacher_source(unit, data.section_id),
                checked_by=CheckedBy.TEACHER, created_by=actor.id,
            )
            if not self.ctx.bank.add(question, self.ctx.clock.now()):
                raise Conflict("This unit already has that question")
            self.ctx.log(actor, "question_bank.add", "question", question.id, unit_id=unit.id)
        return question

    def edit(self, actor: Staff, question_id: str, data: QuestionInput) -> BankQuestion:
        with self.ctx.tx.transaction():
            current = self._get(question_id)
            reviewer = actor.can(Permission.QUESTION_BANK_APPROVE)
            if not reviewer:
                self._may_write(actor)
                if current.status != QuestionStatus.DRAFT:
                    raise PermissionDenied("Only an academic lead can change a reviewed question")
            unit = self._unit(current.unit_id)
            section_id = self._section(unit, data.section_id) if data.section_id else current.section_id
            changed_key = (data.question, list(data.options), data.answer_index) != (
                current.question, list(current.options), current.answer_index)
            question = BankQuestion(
                id=current.id, unit_id=current.unit_id, question=data.question, options=tuple(data.options),
                answer_index=data.answer_index, explanation=data.explanation, section_id=section_id,
                source=current.source if section_id == current.section_id else _teacher_source(unit, section_id),
                status=current.status, checked_by=CheckedBy.TEACHER if changed_key else current.checked_by,
                created_by=current.created_by, reviewed_by=actor.id if reviewer and current.status != QuestionStatus.DRAFT else current.reviewed_by,
            )
            if question.key != current.key and any(q.key == question.key for q in self.ctx.bank.list(unit.id)):
                raise Conflict("This unit already has that question")
            self.ctx.bank.save(question, self.ctx.clock.now())
            self.ctx.log(actor, "question_bank.edit", "question", question.id, unit_id=unit.id)
        return question

    def review(self, actor: Staff, question_id: str, approve: bool) -> BankQuestion:
        require(actor, Permission.QUESTION_BANK_APPROVE)
        with self.ctx.tx.transaction():
            current = self._get(question_id)
            status = QuestionStatus.APPROVED if approve else QuestionStatus.REJECTED
            question = replace(current, status=status, reviewed_by=actor.id)
            self.ctx.bank.save(question, self.ctx.clock.now())
            self.ctx.log(actor, f"question_bank.{'approve' if approve else 'reject'}", "question", question.id,
                         unit_id=question.unit_id)
        return question

    # ---------------------------------------------------------- question packs

    def export_pack(self, actor: Staff, unit_id: str | None = None) -> dict:
        """The approved questions (of one unit, or all), as a file another school can import."""
        self._may_read(actor)
        units = [self._unit(unit_id)] if unit_id else self.ctx.catalog.units()
        questions = [pack_entry(q) for u in units for q in self.ctx.bank.list(u.id, QuestionStatus.APPROVED)]
        self.ctx.log(actor, "question_bank.export", "unit", unit_id or "", questions=len(questions))
        return {"format": PACK_FORMAT, "version": PACK_VERSION, "exported_at": self.ctx.clock.now(),
                "questions": questions}

    def import_pack(self, actor: Staff, data: object, approve: bool = False) -> PackReport:
        """Add a pack's questions. They wait for review here, unless a reviewer approves them at once."""
        self._may_write(actor)
        if approve:
            require(actor, Permission.QUESTION_BANK_APPROVE)
        entries = pack_questions(data)
        units = {u.id: u for u in self.ctx.catalog.units()}
        added = duplicates = unknown = unusable = 0
        now = self.ctx.clock.now()
        with self.ctx.tx.transaction():
            for raw in entries:
                unit = units.get(str(raw.get("unit_id")))
                if unit is None:
                    unknown += 1
                    continue
                try:
                    section_id = raw.get("section_id") if unit.section(str(raw.get("section_id"))) else None
                    question = BankQuestion(
                        id=self.ctx.ids.new_id(), unit_id=unit.id, question=str(raw["question"]),
                        options=tuple(str(o) for o in raw["options"]), answer_index=int(raw["answer_index"]),
                        explanation=str(raw.get("explanation") or ""), section_id=section_id,
                        source=_public_source(raw.get("source") if isinstance(raw.get("source"), dict) else {}),
                        status=QuestionStatus.APPROVED if approve else QuestionStatus.DRAFT,
                        checked_by=CheckedBy(raw.get("checked_by", "teacher")), created_by=actor.id,
                        reviewed_by=actor.id if approve else None,
                    )
                except (ValidationFailed, KeyError, TypeError, ValueError):
                    unusable += 1
                    continue
                if self.ctx.bank.add(question, now):
                    added += 1
                else:
                    duplicates += 1
            self.ctx.log(actor, "question_bank.import", "", "", added=added, duplicates=duplicates,
                         unknown_units=unknown, unusable=unusable, approved=approve)
        return PackReport(added, duplicates, unknown, unusable, approve)

    # --------------------------------------------------------- building quizzes

    def quiz_questions(self, unit_id: str, size: int = BANK_QUIZ_SIZE, rng: random.Random | None = None) -> list[dict] | None:
        """Questions for an instant quiz, or None if the unit has too few approved ones.

        Options are shuffled each time so students cannot learn answer positions.
        """
        approved = self.ctx.bank.list(unit_id, QuestionStatus.APPROVED)
        if len(approved) < MIN_BANK_QUIZ:
            return None
        rng = rng or random.Random()
        chosen = rng.sample(approved, min(size, len(approved)))
        out = []
        for q in chosen:
            order = list(range(4))
            rng.shuffle(order)
            item = q.as_quiz_question()
            item["options"] = [q.options[i] for i in order]
            item["answer_index"] = order.index(q.answer_index)
            item["checked_by"] = str(q.checked_by)
            out.append(item)
        return out

    # ---------------------------------------------------------------- helpers

    def _may_read(self, actor: Staff) -> None:
        if not (actor.can(Permission.UNITS_MANAGE) or actor.can(Permission.QUESTION_BANK_APPROVE)):
            raise PermissionDenied("You do not have permission to do this", permission=str(Permission.UNITS_MANAGE))

    _may_write = _may_read

    def _unit(self, unit_id: str) -> CatalogUnit:
        unit = self.ctx.catalog.unit(unit_id)
        if unit is None:
            raise NotFound("Unit not found")
        return unit

    def _get(self, question_id: str) -> BankQuestion:
        question = self.ctx.bank.get(question_id)
        if question is None:
            raise NotFound("Question not found")
        return question

    @staticmethod
    def _section(unit: CatalogUnit, section_id: str | None) -> str | None:
        if not section_id:
            return None
        if unit.section(section_id) is None:
            raise ValidationFailed("That section is not in this unit")
        return section_id


def _public_source(source: dict) -> dict:
    return {k: source[k] for k in ("unit", "section", "page", "grade") if k in source}


def _teacher_source(unit: CatalogUnit, section_id: str | None) -> dict:
    section = unit.section(section_id) if section_id else None
    source = {"unit": unit.label, "section": f"{section.number} {section.title}" if section else unit.label, "grade": unit.grade}
    return source


def _tried(unit: CatalogUnit) -> str:
    return f"write_ahead:{unit.id}"
