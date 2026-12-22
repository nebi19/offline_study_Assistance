"""Try again: the exercises a signed-in student got wrong and has not yet answered right.

Only answers that were surely wrong are kept (marked by the calculator or the
teacher's answer key, not by the language model alone), so the list never
asks a student to redo something they had right.
"""

from __future__ import annotations

from ...domain.school.learning import Mistake
from .context import SchoolContext
from .students import Learner

MAX_MISTAKES = 60


class MistakesService:
    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    def for_learner(self, learner: Learner | None) -> list[Mistake]:
        if learner is None or learner.student_id is None:
            return []
        units = {u.id for u in self.ctx.catalog.units()}
        return [m for m in self.ctx.activity.mistakes(learner.student_id, MAX_MISTAKES) if m.unit_id in units]
