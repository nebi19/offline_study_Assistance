"""The mastery grid: every student of a class against every unit the class studies.

Each cell pools the student's quizzes, textbook exercises and contest answers
in that unit (see domain/school/mastery.py). Teachers use it to see at a
glance who needs help with what, and which unit the whole class finds hard.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from ...domain.errors import NotFound
from ...domain.school.contests import Phase
from ...domain.school.entities import ClassSection, Staff
from ...domain.school.learning import CatalogUnit
from ...domain.school.mastery import Evidence, Level
from ...domain.school.roles import Permission
from ...domain.school.students import EnrolledStudent
from .context import SchoolContext


@dataclass(frozen=True)
class MasteryRow:
    enrolled: EnrolledStudent
    cells: list[Evidence]             # one per unit, in the grid's unit order

    def count(self, level: Level) -> int:
        return sum(1 for c in self.cells if c.level == level)


@dataclass(frozen=True)
class MasteryGrid:
    section: ClassSection
    units: list[CatalogUnit]
    rows: list[MasteryRow]

    def unit_counts(self, index: int) -> dict[Level, int]:
        """How many students are at each level in one unit."""
        out = {level: 0 for level in Level}
        for row in self.rows:
            out[row.cells[index].level] += 1
        return out


class MasteryService:
    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    def grid(self, actor: Staff, class_id: str) -> MasteryGrid:
        return self._grid(self.ctx.require_class(actor, Permission.INSIGHTS_VIEW, class_id))

    def build(self, class_id: str) -> MasteryGrid:
        """The grid without a staff check: for a 1-to-5 leader's view of their own group."""
        section = self.ctx.classes.get(class_id)
        if section is None:
            raise NotFound("Class not found")
        return self._grid(section)

    def _grid(self, section: ClassSection) -> MasteryGrid:
        hidden_school = self.ctx.learning.school_hidden_units()
        hidden_class = self.ctx.learning.class_visibility(section.id)
        units = sorted((u for u in self.ctx.catalog.units()
                        if u.grade == section.grade and not hidden_class.get(u.id, u.id in hidden_school)),
                       key=lambda u: (u.number, u.id))
        unit_of_section = {s.id: u.id for u in units for s in u.sections}

        best_quiz: dict[tuple[str, str], tuple[int, int]] = {}
        for q in self.ctx.learning.quiz_results(section.id):
            if not q.student_id or not q.total:
                continue
            key = (q.student_id, q.unit_id)
            if key not in best_quiz or q.score / q.total > best_quiz[key][0] / best_quiz[key][1]:
                best_quiz[key] = (q.score, q.total)

        exercises = self.ctx.learning.exercise_tallies(section.id)

        read: dict[tuple[str, str], int] = defaultdict(int)
        for (student_id, section_id) in self.ctx.learning.completed_sections(section.id):
            if section_id in unit_of_section:
                read[(student_id, unit_of_section[section_id])] += 1

        contest: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0])
        now = self.ctx.clock.now()
        for c in self.ctx.contests.list({section.id}):
            if c.phase(now) != Phase.ENDED:          # answers can still change: a level must not tell which are right
                continue
            for s in self.ctx.contests.submissions(c.id):
                if s.practice or not 0 <= s.problem_no < len(c.problems):
                    continue
                tally = contest[(s.student_id, c.problems[s.problem_no].unit_id)]
                tally[0] += int(s.correct)
                tally[1] += 1

        rows = []
        for e in self.ctx.students.in_class(section.id):
            sid = e.student.id
            cells = []
            for u in units:
                k = (sid, u.id)
                qr, qt = best_quiz.get(k, (0, 0))
                er, et = exercises.get(k, (0, 0))
                cr, ca = contest.get(k, (0, 0))
                cells.append(Evidence(qr, qt, er, et, cr, ca, read.get(k, 0), len(u.sections)))
            rows.append(MasteryRow(e, cells))
        return MasteryGrid(section, units, rows)
