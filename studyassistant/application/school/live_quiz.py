"""Live class quiz: a teacher runs a quiz game on the board, the class answers on the lab computers.

Questions come only from the question bank's approved questions, so a game
starts at once and never waits for the AI model. Students join with a
6-digit code shown on the board.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass

from ...domain.errors import AuthenticationFailed, Conflict, NotFound, ValidationFailed
from ...domain.school.entities import Staff
from ...domain.school.live_quiz import QUESTION_COUNTS, LiveGame, LiveQuestion, Phase, Player
from ...domain.school.question_bank import MIN_BANK_QUIZ
from ...domain.school.roles import Permission
from .context import SchoolContext
from .question_bank import QuestionBankService
from .students import Learner


@dataclass(frozen=True)
class Joined:
    game: LiveGame
    player: Player
    token: str  # the player's key for answering; only its digest is kept


class LiveQuizService:
    def __init__(self, ctx: SchoolContext, bank: QuestionBankService) -> None:
        self.ctx = ctx
        self.bank = bank
        self._lock = threading.Lock()  # answers from a whole class arrive at the same moment

    # ---------------------------------------------------------------- the host

    def start(self, actor: Staff, class_id: str, unit_id: str, count: int = 10, seconds: int = 20) -> LiveGame:
        section = self.ctx.require_class(actor, Permission.UNITS_MANAGE, class_id)
        unit = self.ctx.catalog.unit(unit_id)
        if unit is None:
            raise NotFound("Unit not found")
        if not QUESTION_COUNTS[0] <= count <= QUESTION_COUNTS[1]:
            raise ValidationFailed(f"Choose {QUESTION_COUNTS[0]}-{QUESTION_COUNTS[1]} questions")
        picked = self.bank.quiz_questions(unit.id, size=count)
        if picked is None:
            raise Conflict(f"This unit needs at least {MIN_BANK_QUIZ} approved questions in the question bank",
                           unit_id=unit.id)
        questions = [LiveQuestion(q["question"], tuple(q["options"]), q["answer_index"], q.get("explanation", ""))
                     for q in picked]
        now = self.ctx.clock.now()
        with self._lock:
            self._clear_old(now)
            for old in self.ctx.live_games.all():  # one game per class at a time
                if old.class_section_id == section.id and old.active:
                    self._finish(old, actor)
            game = LiveGame(self.ctx.ids.new_id(), self._new_code(), section.id, section.label, unit.id, unit.label,
                            actor.id, questions, seconds, now)
            self.ctx.live_games.add(game)
        self.ctx.log(actor, "live_quiz.started", "class_section", section.id, unit_id=unit.id,
                     questions=len(questions))
        return game

    def host(self, actor: Staff, game_id: str) -> LiveGame:
        game = self._hosted(actor, game_id)
        with self._lock:
            game.tick(self.ctx.clock.now())
        return game

    def advance(self, actor: Staff, game_id: str) -> LiveGame:
        game = self._hosted(actor, game_id)
        with self._lock:
            game.advance(self.ctx.clock.now())
            if game.phase == Phase.FINISHED:
                self._log_finish(game, actor)
        return game

    def end(self, actor: Staff, game_id: str) -> LiveGame:
        game = self._hosted(actor, game_id)
        with self._lock:
            if game.active:
                self._finish(game, actor)
        return game

    # ---------------------------------------------------------- the students

    def for_class(self, learner: Learner | None) -> LiveGame | None:
        """The game the learner's class is playing now, so the page can offer it."""
        if learner is None:
            return None
        return next((g for g in self.ctx.live_games.all() if g.class_section_id == learner.class_section_id
                     and g.active and not g.expired(self.ctx.clock.now())), None)

    def join(self, code: str, name: str, learner: Learner | None) -> Joined:
        game = self._by_code(code)
        if learner and learner.class_section_id != game.class_section_id:
            raise Conflict("This quiz is for another class. Check the code on the board.")
        student_id = learner.student_id if learner else None
        if student_id:
            student = self.ctx.students.get(student_id)
            if student:  # "Rahel D.", or the full name when two share it
                taken = {p.name.casefold() for p in game.player_list() if p.student_id != student_id}
                name = _short_name(student.full_name)
                name = student.full_name[:20] if name.casefold() in taken else name
        token = self.ctx.tokens.new_token()
        with self._lock:
            player = game.join(Player(self.ctx.ids.new_id(), name, self.ctx.tokens.digest(token), student_id))
        return Joined(game, player, token)

    def play(self, code: str, token: str) -> tuple[LiveGame, Player]:
        game, player = self._player(code, token)
        with self._lock:
            game.tick(self.ctx.clock.now())
        return game, player

    def answer(self, code: str, token: str, index: int, choice: int) -> tuple[LiveGame, Player]:
        game, player = self._player(code, token)
        with self._lock:
            game.answer(player, index, choice, self.ctx.clock.now())
        return game, player

    # ---------------------------------------------------------------- helpers

    def _hosted(self, actor: Staff, game_id: str) -> LiveGame:
        game = self.ctx.live_games.get(game_id)
        if game is None:
            raise NotFound("This live quiz has ended")
        if game.host_staff_id != actor.id:
            self.ctx.require_class(actor, Permission.UNITS_MANAGE, game.class_section_id)
        return game

    def _by_code(self, code: str) -> LiveGame:
        game = self.ctx.live_games.by_code("".join(ch for ch in str(code) if ch.isdigit()))
        if game is None or game.expired(self.ctx.clock.now()):
            raise NotFound("No quiz with that code is running. Check the code on the board.")
        return game

    def _player(self, code: str, token: str) -> tuple[LiveGame, Player]:
        game = self.ctx.live_games.by_code(code) or next(
            (g for g in self.ctx.live_games.all() if g.code == code), None)  # a finished game still shows results
        digest = self.ctx.tokens.digest(token) if token else ""
        player = next((p for p in game.player_list() if p.token_digest == digest), None) if game and digest else None
        if game is None or player is None:
            raise AuthenticationFailed("Join the quiz again with the code on the board")
        return game, player

    def _new_code(self) -> str:
        used = {g.code for g in self.ctx.live_games.all()}
        while True:
            code = self.ctx.tokens.new_pin(6)
            if code not in used and not code.startswith("0"):
                return code

    def _clear_old(self, now: float) -> None:
        for game in self.ctx.live_games.all():
            if game.expired(now):
                self.ctx.live_games.remove(game.id)

    def _keep(self, game: LiveGame) -> None:
        """Store the finished game for history and review. Once per game: saving again changes nothing.

        A game ended before the first question, or that nobody joined, has nothing to look back at.
        """
        if game.asked > 0 and game.players:
            self.ctx.live_results.save(game.result(self.ctx.clock.now()))

    def _finish(self, game: LiveGame, actor: Staff) -> None:
        game.finish()
        self._log_finish(game, actor)

    def _log_finish(self, game: LiveGame, actor: Staff) -> None:
        self._keep(game)
        players = game.player_list()
        asked = game.index + 1
        right = sum(p.correct for p in players)
        self.ctx.log(actor, "live_quiz.finished", "class_section", game.class_section_id, unit_id=game.unit_id,
                     players=len(players), questions=asked,
                     average_percent=round(100 * right / (asked * len(players))) if players and asked > 0 else None)


def _short_name(full_name: str) -> str:
    """'Rahel Desta' → 'Rahel D.': enough for the board, less for a projector to show."""
    parts = full_name.split()
    if not parts:
        return "Student"
    return f"{parts[0]} {parts[1][0]}." if len(parts) > 1 else parts[0]

