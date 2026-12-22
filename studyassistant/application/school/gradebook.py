"""Gradebook: assessment plans, mark entry, marks from app quizzes, submit and lock.

A teacher enters marks for the classes and subjects they teach. The academic
lead (or director) sets the plan and locks finished marks; changes after that
need them to reopen the sheet. Every change to a saved mark is logged.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ...domain.errors import Conflict, NotFound, PermissionDenied, ValidationFailed
from ...domain.school.entities import ClassSection, Staff, Subject, Term, grade_order
from ...domain.school.gradebook import (
    Cell,
    Component,
    MarkSource,
    SheetStatus,
    check_plan,
    number,
    parse_mark,
    total,
)
from ...domain.school.learning import Assignment, AssignmentKind
from ...domain.school.roles import Permission
from ...domain.school.students import EnrolledStudent
from ..tables import Sheet
from .context import SchoolContext, require


@dataclass(frozen=True)
class ComponentInput:
    name: str
    weight: float
    max_mark: float
    id: str | None = None  # set when changing an existing one


@dataclass(frozen=True)
class MarkInput:
    student_id: str
    component_id: str
    value: str  # as typed; empty clears the mark


@dataclass(frozen=True)
class MarkRow:
    entry: EnrolledStudent
    cells: dict[str, Cell]        # by component id
    quizzes_done: dict[str, int]  # by component id, where quizzes count
    total: float | None
    missing: int


@dataclass(frozen=True)
class MarkList:
    section: ClassSection
    subject: Subject
    term: Term
    components: list[Component]
    quizzes: dict[str, list[str]]     # component id: assignment ids that count
    class_quizzes: list[Assignment]   # quizzes set for this class
    rows: list[MarkRow]
    status: SheetStatus
    can_edit: bool
    can_lock: bool

    @property
    def missing(self) -> int:
        return sum(r.missing for r in self.rows)


@dataclass(frozen=True)
class ResultRow:
    entry: EnrolledStudent
    totals: dict[str, float | None]  # by subject id
    average: float | None            # only when every subject is complete


@dataclass
class MarkImportRow:
    line: int
    roster_no: str
    full_name: str
    changes: int = 0
    errors: list[str] = field(default_factory=list)


@dataclass
class MarkImport:
    rows: list[MarkImportRow]
    columns: list[str]
    committed: bool = False

    @property
    def ok(self) -> bool:
        return all(not r.errors for r in self.rows)

    @property
    def changes(self) -> int:
        return sum(r.changes for r in self.rows)


@dataclass(frozen=True)
class SubjectAccess:
    subject: Subject
    can_edit: bool


class GradebookService:
    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    # ------------------------------------------------------------------ plan

    def plan(self, actor: Staff, subject_id: str, grade: str, term_id: str) -> list[Component]:
        if not (actor.can(Permission.MARKS_ENTER) or actor.can(Permission.MARKS_LOCK)):
            raise PermissionDenied("You do not have permission to do this")
        self._subject(subject_id)
        return self.ctx.gradebook.components(subject_id, grade, self._term(term_id).id)

    def set_plan(self, actor: Staff, subject_id: str, grade: str, term_id: str, inputs: list[ComponentInput]) -> list[Component]:
        """Set how a subject is assessed in every class of a grade this term.

        Parts that already have marks can be renamed or reweighted, not removed.
        """
        require(actor, Permission.MARKS_LOCK)
        with self.ctx.tx.transaction():
            subject, term = self._subject(subject_id), self._term(term_id)
            grade_order_or_error(grade)
            current = {c.id: c for c in self.ctx.gradebook.components(subject.id, grade, term.id)}
            unknown = [i.id for i in inputs if i.id and i.id not in current]
            if unknown:
                raise NotFound("An assessment was removed meanwhile. Reload the page.")
            components = [Component(i.id or self.ctx.ids.new_id(), i.name, float(i.weight), float(i.max_mark)) for i in inputs]
            if len({c.id for c in components}) != len(components):
                raise ValidationFailed("An assessment is listed twice")
            check_plan(components)
            closed = [c.label for c in self.ctx.classes.list(term.academic_year_id) if c.grade == grade
                      and self.ctx.gradebook.sheet_status(c.id, subject.id, term.id) != SheetStatus.OPEN]
            if closed:
                raise Conflict(f"Marks of {', '.join(sorted(closed))} are submitted or locked. Reopen them first.")
            highest = self.ctx.gradebook.highest_marks(list(current))
            for c in current.values():
                if c.id in highest and c.id not in {n.id for n in components}:
                    raise Conflict(f"{c.name} already has marks, so it cannot be removed")
            for c in components:
                if highest.get(c.id, 0) > c.max_mark:
                    raise Conflict(f"{c.name} has a mark of {number(highest[c.id])}, above {number(c.max_mark)}")
            self.ctx.gradebook.save_components(subject.id, grade, term.id, components)
            self.ctx.log(actor, "gradebook.plan_set", "subject", subject.id, grade=grade, term=term.name,
                         plan=", ".join(f"{c.name} {number(c.weight)}%" for c in components))
        return components

    # ------------------------------------------------------------- mark list

    def subjects(self, actor: Staff, class_id: str) -> list[SubjectAccess]:
        """Subjects whose marks this staff member may see in a class."""
        section = self.ctx.school_class(class_id)
        teaches = {t.subject_id for t in self.ctx.teaching.list(staff_id=actor.id, class_section_id=section.id)}
        sees_all = actor.can(Permission.MARKS_LOCK) or (
            section.homeroom_staff_id == actor.id and actor.can(Permission.MARKS_ENTER))
        return [
            SubjectAccess(s, s.id in teaches and actor.can(Permission.MARKS_ENTER))
            for s in sorted(self.ctx.subjects.list(), key=lambda s: s.name_en)
            if s.active and (sees_all or (s.id in teaches and actor.can(Permission.MARKS_ENTER)))
        ]

    def mark_list(self, actor: Staff, class_id: str, subject_id: str, term_id: str) -> MarkList:
        access = next((a for a in self.subjects(actor, class_id) if a.subject.id == subject_id), None)
        if access is None:
            raise PermissionDenied("You do not teach this subject in this class")
        return self._mark_list(actor, self.ctx.class_section(class_id), access, self._term(term_id))

    def class_mark_lists(self, section: ClassSection, term: Term) -> list[MarkList]:
        """Every planned subject's marks in a class. For use cases that check permission themselves."""
        subjects = sorted((s for s in self.ctx.subjects.list() if s.active), key=lambda s: s.name_en)
        lists = [self._mark_list(None, section, SubjectAccess(s, False), term) for s in subjects]
        return [m for m in lists if m.components]

    def _mark_list(self, actor: Staff | None, section: ClassSection, access: SubjectAccess, term: Term) -> MarkList:
        if term.academic_year_id != section.academic_year_id:
            raise ValidationFailed("That term is not in this class's year")
        gb, subject = self.ctx.gradebook, access.subject
        components = gb.components(subject.id, section.grade, term.id)
        status = gb.sheet_status(section.id, subject.id, term.id)
        class_quizzes = [a for a in self.ctx.learning.assignments(section.id, include_archived=True)
                         if a.kind == AssignmentKind.QUIZ and not a.student_ids]   # practice for a few never counts for marks
        in_class = {a.id for a in class_quizzes}
        counted = {cid: [a for a in ids if a in in_class] for cid, ids in gb.quiz_links([c.id for c in components]).items()}
        counted = {cid: ids for cid, ids in counted.items() if ids}
        best = self._best_quiz_scores(section.id) if counted else {}
        saved = gb.marks([c.id for c in components])
        rows = []
        for e in self.ctx.students.in_class(section.id):
            cells: dict[str, Cell] = {}
            done: dict[str, int] = {}
            for c in components:
                mark = saved.get((c.id, e.student.id))
                if c.id in counted:
                    shares = [best[(e.student.id, a)] for a in counted[c.id] if (e.student.id, a) in best]
                    done[c.id] = len(shares)
                    # While the sheet is open, quiz marks follow new attempts; typed marks always win.
                    if status == SheetStatus.OPEN and (mark is None or mark.source == MarkSource.QUIZ):
                        mark = None
                        if len(shares) == len(counted[c.id]):
                            mark = Cell(round(sum(shares) / len(shares) * c.max_mark, 2), MarkSource.QUIZ)
                elif mark and mark.source == MarkSource.QUIZ and status == SheetStatus.OPEN:
                    mark = None  # the quizzes no longer count
                if mark:
                    cells[c.id] = mark
            rows.append(MarkRow(e, cells, done, total(components, {k: v.score for k, v in cells.items()}),
                                len(components) - len(cells)))
        return MarkList(
            section, subject, term, components, counted, class_quizzes, rows, status,
            can_edit=access.can_edit and status == SheetStatus.OPEN,
            can_lock=bool(actor and actor.can(Permission.MARKS_LOCK)),
        )

    def _best_quiz_scores(self, class_id: str) -> dict[tuple[str, str], float]:
        best: dict[tuple[str, str], float] = {}
        for r in self.ctx.learning.quiz_results(class_id):
            if r.student_id and r.assignment_id and r.total:
                key = (r.student_id, r.assignment_id)
                best[key] = max(best.get(key, 0.0), r.score / r.total)
        return best

    def save_marks(self, actor: Staff, class_id: str, subject_id: str, term_id: str, marks: list[MarkInput]) -> MarkList:
        """Save typed marks: all of them, or none if one is wrong."""
        with self.ctx.tx.transaction():
            sheet = self._editable(actor, class_id, subject_id, term_id)
            components = {c.id: c for c in sheet.components}
            rows = {r.entry.student.id: r for r in sheet.rows}
            changes, new = [], 0
            for m in marks:
                component, row = components.get(m.component_id), rows.get(m.student_id)
                if component is None or row is None:
                    raise NotFound("The class list or the plan changed. Reload the page.")
                value = parse_mark(m.value, component)
                old = row.cells.get(component.id)
                typed_before = old if old and old.source == MarkSource.MANUAL else None
                if value == (typed_before.score if typed_before else None):
                    continue
                self.ctx.gradebook.set_mark(component.id, row.entry.student.id, value, MarkSource.MANUAL, actor.id, self.ctx.clock.now())
                if typed_before is None:
                    new += 1
                else:
                    after = "empty" if value is None else number(value)
                    changes.append(f"No. {row.entry.enrollment.roster_no}, {component.name}: {number(typed_before.score)} → {after}")
            if changes or new:
                self.ctx.log(actor, "marks.saved", "class_section", class_id, subject_id=subject_id,
                             term=sheet.term.name, new=new, changed=changes)
        return self.mark_list(actor, class_id, subject_id, term_id)

    def set_quizzes(self, actor: Staff, class_id: str, subject_id: str, term_id: str, component_id: str,
                    assignment_ids: list[str]) -> MarkList:
        """Choose which of the class's app quizzes fill in a component."""
        with self.ctx.tx.transaction():
            sheet = self._editable(actor, class_id, subject_id, term_id)
            if component_id not in {c.id for c in sheet.components}:
                raise NotFound("Assessment not found")
            quizzes = {a.id for a in sheet.class_quizzes}
            wanted = list(dict.fromkeys(assignment_ids))
            if not set(wanted) <= quizzes:
                raise NotFound("Quiz not found in this class")
            self.ctx.gradebook.set_quiz_links(component_id, remove=list(quizzes), add=wanted)
            self.ctx.log(actor, "marks.quizzes_chosen", "class_section", class_id, subject_id=subject_id, quizzes=len(wanted))
        return self.mark_list(actor, class_id, subject_id, term_id)

    # ------------------------------------------------------- submit and lock

    def set_status(self, actor: Staff, class_id: str, subject_id: str, term_id: str, status: str) -> MarkList:
        wanted = SheetStatus(status)
        with self.ctx.tx.transaction():
            sheet = self.mark_list(actor, class_id, subject_id, term_id)
            if wanted == sheet.status:
                return sheet
            if not sheet.components:
                raise ValidationFailed("There is no assessment plan yet")
            if wanted == SheetStatus.SUBMITTED and sheet.status == SheetStatus.OPEN:
                if not sheet.can_edit:
                    raise PermissionDenied("Only the subject teacher submits marks")
            elif not sheet.can_lock:
                raise PermissionDenied("Only an academic lead or the director can do this")
            now = self.ctx.clock.now()
            if sheet.status == SheetStatus.OPEN:  # keep quiz marks as they are now
                for row in sheet.rows:
                    for component_id, cell in row.cells.items():
                        if cell.source == MarkSource.QUIZ:
                            self.ctx.gradebook.set_mark(component_id, row.entry.student.id, cell.score, cell.source, actor.id, now)
            self.ctx.gradebook.set_sheet_status(class_id, subject_id, term_id, wanted, actor.id, now)
            self.ctx.log(actor, f"marks.{'reopened' if wanted == SheetStatus.OPEN else wanted}", "class_section", class_id,
                         subject_id=subject_id, term=sheet.term.name, missing=sheet.missing)
        return self.mark_list(actor, class_id, subject_id, term_id)

    # --------------------------------------------------------- result sheet

    def results(self, actor: Staff, class_id: str, term_id: str) -> tuple[ClassSection, Term, list[Subject], list[ResultRow]]:
        """Every subject's total for a class: for the homeroom teacher, academic lead and director."""
        section, term = self.ctx.school_class(class_id), self._term(term_id)
        homeroom = section.homeroom_staff_id == actor.id and actor.can(Permission.MARKS_ENTER)
        if not (homeroom or actor.can(Permission.MARKS_LOCK)):
            raise PermissionDenied("Only the homeroom teacher and the school leadership see all subjects")
        lists = [self._mark_list(actor, section, a, term) for a in self.subjects(actor, class_id)]
        lists = [m for m in lists if m.components]
        rows = []
        for i, entry in enumerate(self.ctx.students.in_class(section.id)):
            mine = [m.rows[i] for m in lists]
            totals = {m.subject.id: r.total for m, r in zip(lists, mine, strict=True)}
            complete = bool(mine) and all(r.missing == 0 for r in mine)
            average = round(sum(r.total or 0 for r in mine) / len(mine), 2) if complete else None
            rows.append(ResultRow(entry, totals, average))
        return section, term, [m.subject for m in lists], rows

    # -------------------------------------------------------- Excel in / out

    def mark_list_sheet(self, actor: Staff, class_id: str, subject_id: str, term_id: str) -> tuple[str, Sheet]:
        require(actor, Permission.DATA_EXPORT)
        m = self.mark_list(actor, class_id, subject_id, term_id)
        rows = [[r.entry.enrollment.roster_no, r.entry.student.full_name, r.entry.student.sex.value,
                 *(r.cells[c.id].score if c.id in r.cells else None for c in m.components), r.total] for r in m.rows]
        self.ctx.log(actor, "export.marks", "class_section", class_id, subject_id=subject_id, term=m.term.name)
        headers = ["No.", "Name", "Sex", *(column_title(c) for c in m.components), "Total (100)"]
        return f"{m.section.label} {m.subject.code} {m.term.name}", Sheet(f"{m.section.label} {m.subject.code}", headers, rows)

    def result_sheet(self, actor: Staff, class_id: str, term_id: str) -> tuple[str, Sheet]:
        require(actor, Permission.DATA_EXPORT)
        section, term, subjects, rows = self.results(actor, class_id, term_id)
        self.ctx.log(actor, "export.results", "class_section", class_id, term=term.name)
        return f"{section.label} results {term.name}", Sheet(
            f"{section.label} results", ["No.", "Name", "Sex", *(s.name_en for s in subjects), "Average"],
            [[r.entry.enrollment.roster_no, r.entry.student.full_name, r.entry.student.sex.value,
              *(r.totals[s.id] for s in subjects), r.average] for r in rows])

    def import_marks(self, actor: Staff, class_id: str, subject_id: str, term_id: str, table: list[list[str]],
                     *, commit: bool = False) -> MarkImport:
        """Marks from a filled-in mark list. Empty cells leave marks as they are."""
        sheet = self._editable(actor, class_id, subject_id, term_id)
        if not sheet.components:
            raise ValidationFailed("There is no assessment plan yet")
        if not table or not any(table[0]):
            raise ValidationFailed("The file is empty")
        header = [h.strip().casefold() for h in table[0]]
        number_col = next((i for i, h in enumerate(header) if h in ("no.", "no", "roster no", "roster number", "roster_no", "ተ.ቁ")), None)
        name_col = next((i for i, h in enumerate(header) if h in ("name", "full name", "full_name", "ስም")), None)
        columns = {i: c for c in sheet.components for i, h in enumerate(header)
                   if h in (c.name.casefold(), column_title(c).casefold())}
        if number_col is None or not columns:
            raise ValidationFailed("The first row must name the columns: No. and at least one assessment. "
                                   "Download the mark list and fill that in.")
        by_number = {str(r.entry.enrollment.roster_no): r for r in sheet.rows}
        result, marks, seen = MarkImport([], [c.name for c in columns.values()]), [], set()
        for line, cells in enumerate(table[1:], 2):
            get = lambda i, cells=cells: cells[i].strip() if i is not None and i < len(cells) else ""  # noqa: E731
            if not any(c.strip() for c in cells):
                continue
            out = MarkImportRow(line, get(number_col), get(name_col))
            result.rows.append(out)
            row = by_number.get(out.roster_no)
            if row is None:
                out.errors.append(f"No student number {out.roster_no or '(empty)'} in {sheet.section.label}")
                continue
            if out.roster_no in seen:
                out.errors.append("This student is listed twice")
            seen.add(out.roster_no)
            if out.full_name and _same_name(out.full_name) != _same_name(row.entry.student.full_name):
                out.errors.append(f"Number {out.roster_no} is {row.entry.student.full_name}, not {out.full_name}")
            for i, c in columns.items():
                try:
                    value = parse_mark(get(i), c)
                except ValidationFailed as exc:
                    out.errors.append(exc.message)
                    continue
                old = row.cells.get(c.id)
                if value is not None and (old is None or old.score != value):
                    out.changes += 1
                    marks.append(MarkInput(row.entry.student.id, c.id, str(value)))
        if commit and result.ok:
            self.save_marks(actor, class_id, subject_id, term_id, marks)
            result.committed = True
        return result

    # --------------------------------------------------------------- helpers

    def _editable(self, actor: Staff, class_id: str, subject_id: str, term_id: str) -> MarkList:
        sheet = self.mark_list(actor, class_id, subject_id, term_id)
        if sheet.can_edit:
            return sheet
        if sheet.status != SheetStatus.OPEN:
            raise Conflict(f"These marks are {sheet.status}. Ask the academic lead to reopen them.")
        raise PermissionDenied("Only the subject teacher enters marks")

    def _subject(self, subject_id: str) -> Subject:
        subject = next((s for s in self.ctx.subjects.list() if s.id == subject_id), None)
        if subject is None:
            raise NotFound("Subject not found")
        return subject

    def _term(self, term_id: str) -> Term:
        term = next((t for y in self.ctx.years.list() for t in y.terms if t.id == term_id), None)
        if term is None:
            raise NotFound("Term not found")
        return term


def grade_order_or_error(grade: str) -> int:
    try:
        return grade_order(grade)
    except ValueError:
        raise ValidationFailed("Unknown grade") from None


def column_title(c: Component) -> str:
    return f"{c.name} ({number(c.max_mark)})"


def _same_name(name: str) -> str:
    return " ".join(name.split()).casefold()
