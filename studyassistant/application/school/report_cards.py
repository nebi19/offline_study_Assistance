"""Report cards: each student's results for the whole year, with rank, conduct and remarks.

The marks come from the gradebook (one total per subject and term). The
homeroom teacher adds conduct and a remark per term; the academic lead and
director can too. Printing is done by the browser.
"""

from __future__ import annotations

from dataclasses import dataclass

from ...domain.errors import NotFound, PermissionDenied, ValidationFailed
from ...domain.school.attendance import Summary
from ...domain.school.entities import AcademicYear, ClassSection, Staff, Subject, Term
from ...domain.school.report_cards import PASS_MARK, Remark, mean, rank
from ...domain.school.roles import Permission
from ...domain.school.students import EnrolledStudent
from .context import SchoolContext
from .gradebook import GradebookService


@dataclass(frozen=True)
class TermResult:
    term: Term
    totals: dict[str, float | None]   # by subject id
    average: float | None
    rank: int | None
    remark: Remark
    attendance: Summary = Summary()


@dataclass(frozen=True)
class ReportCard:
    entry: EnrolledStudent
    terms: tuple[TermResult, ...]
    subject_averages: dict[str, float | None]   # over the year, by subject id
    average: float | None
    rank: int | None

    @property
    def below_pass(self) -> bool:
        return self.average is not None and self.average < PASS_MARK


@dataclass(frozen=True)
class ClassReport:
    section: ClassSection
    year: AcademicYear
    terms: tuple[Term, ...]          # terms with an assessment plan
    subjects: tuple[Subject, ...]
    homeroom: Staff | None
    cards: tuple[ReportCard, ...]

    @property
    def ranked(self) -> int:
        """How many students have a year rank (the 'out of' on the card)."""
        return sum(1 for c in self.cards if c.rank is not None)


class ReportCardService:
    def __init__(self, ctx: SchoolContext, gradebook: GradebookService) -> None:
        self.ctx = ctx
        self.gradebook = gradebook

    def for_class(self, actor: Staff, class_id: str) -> ClassReport:
        section = self._check(actor, class_id)
        year = self.ctx.years.get(section.academic_year_id)
        if year is None:
            raise NotFound("Academic year not found")
        students = self.ctx.students.in_class(section.id)
        remarks = self.ctx.gradebook.remarks(section.id)
        subjects: dict[str, Subject] = {}
        per_term: list[tuple[Term, dict[str, dict[str, float | None]], dict[str, float | None]]] = []
        for term in sorted(year.terms, key=lambda t: t.sequence):
            _, _, term_subjects, rows = self.gradebook.results(actor, class_id, term.id)
            if not term_subjects:
                continue
            subjects.update({s.id: s for s in term_subjects})
            per_term.append((term, {r.entry.student.id: r.totals for r in rows},
                             {r.entry.student.id: r.average for r in rows}))
        term_ranks = [rank(averages) for _, _, averages in per_term]
        present = [self.ctx.attendance.summaries(section.id, term.starts_on, term.ends_on) for term, _, _ in per_term]
        year_averages = {e.student.id: mean([averages.get(e.student.id) for _, _, averages in per_term])
                         for e in students}
        year_ranks = rank(year_averages)
        cards = []
        for e in students:
            sid = e.student.id
            results = tuple(
                TermResult(term, totals.get(sid, {}), averages.get(sid), ranks.get(sid), remarks.get((sid, term.id), Remark()),
                           days.get(sid, Summary()))
                for (term, totals, averages), ranks, days in zip(per_term, term_ranks, present, strict=True))
            by_subject = {s: mean([t.totals.get(s) for t in results if s in t.totals]) for s in subjects}
            cards.append(ReportCard(e, results, by_subject, year_averages[sid], year_ranks.get(sid)))
        homeroom = self.ctx.staff.get(section.homeroom_staff_id) if section.homeroom_staff_id else None
        return ClassReport(section, year, tuple(t for t, _, _ in per_term), tuple(subjects.values()), homeroom, tuple(cards))

    def set_remark(self, actor: Staff, class_id: str, student_id: str, term_id: str, conduct: str, remark: str) -> Remark:
        section = self._check(actor, class_id)
        year = self.ctx.years.get(section.academic_year_id)
        term = next((t for t in (year.terms if year else ()) if t.id == term_id), None)
        if term is None:
            raise NotFound("Term not found")
        if term.locked:
            raise ValidationFailed(f"{term.name} is closed; its report cards can no longer change")
        if not any(e.student.id == student_id for e in self.ctx.students.in_class(section.id)):
            raise NotFound("Student not found in this class")
        value = Remark(conduct, remark)
        self.ctx.gradebook.set_remark(section.id, student_id, term.id, value, actor.id, self.ctx.clock.now())
        self.ctx.log(actor, "report_card.remark", "student", student_id, class_section=section.id, term=term.name)
        return value

    def _check(self, actor: Staff, class_id: str) -> ClassSection:
        section = self.ctx.school_class(class_id)
        homeroom = section.homeroom_staff_id == actor.id and actor.can(Permission.MARKS_ENTER)
        if not (homeroom or actor.can(Permission.MARKS_LOCK)):
            raise PermissionDenied("Only the homeroom teacher and the school leadership prepare report cards")
        return section
