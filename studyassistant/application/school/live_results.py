"""Looking back at finished live class quizzes.

The game is played in memory (``live_quiz.py``); when it finishes, or the
teacher ends it early, one copy is stored (``LiveResultRepository``). Here a
signed-in student sees their own answers (their games are listed in
"My work", ``my_work.py``), and a teacher sees,
per game, which questions the class found hard.

Privacy: a student sees their own answers and only the podium names the
game already showed on the board, never other players' answers. Players who
joined without signing in are not linked to anyone.
"""

from __future__ import annotations

from dataclasses import dataclass

from ...domain.errors import NotFound, PermissionDenied
from ...domain.school.entities import Staff
from ...domain.school.live_quiz import GameResult, PlayerResult
from ...domain.school.roles import Permission
from .context import SchoolContext, require
from .students import Learner


@dataclass(frozen=True)
class StudentReview:
    """A student's own game: their answer to every question asked, and the podium."""

    game: GameResult
    me: PlayerResult


@dataclass(frozen=True)
class QuestionReport:
    no: int
    percent_correct: int | None
    answered: int
    hard: bool


@dataclass(frozen=True)
class GameReport:
    """For the teacher: every question's share of right answers and every player's points."""

    game: GameResult
    questions: list[QuestionReport]


class LiveResultsService:
    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    # ---------------------------------------------------------- the students

    def review(self, learner: Learner | None, game_id: str) -> StudentReview:
        if learner is None or not learner.student_id:
            raise PermissionDenied("Sign in to see your past quizzes")
        game = self.ctx.live_results.get(game_id)
        me = game.player_of(learner.student_id) if game else None
        if game is None or me is None:
            raise NotFound("Quiz not found")
        return StudentReview(game, me)

    # ----------------------------------------------------------- the teacher

    def for_class(self, actor: Staff, class_id: str) -> list[GameResult]:
        section = self.ctx.require_class(actor, Permission.UNITS_MANAGE, class_id)
        return self.ctx.live_results.for_class(section.id)

    def report(self, actor: Staff, game_id: str) -> GameReport:
        require(actor, Permission.UNITS_MANAGE)
        game = self.ctx.live_results.get(game_id)
        if game is None:
            raise NotFound("Quiz not found")
        if game.host_staff_id != actor.id:
            self.ctx.require_class(actor, Permission.UNITS_MANAGE, game.class_section_id)
        questions = [QuestionReport(no, game.percent_correct(no), sum(p.answer(no) is not None for p in game.players),
                                    game.hard(no)) for no in range(game.asked)]
        return GameReport(game, questions)
