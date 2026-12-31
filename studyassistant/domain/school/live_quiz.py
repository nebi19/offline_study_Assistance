"""A live class quiz: the questions are on the teacher's screen, students answer on the lab computers.

Like a quiz game show. Each question is open for a few seconds; a right answer
scores more the faster it comes. After each question the class sees the right
answer and the leaderboard. Pure rules: time is passed in, nothing is stored here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from ..errors import Conflict, ValidationFailed

MAX_PLAYERS = 80
QUESTION_COUNTS = (3, 20)        # fewest and most questions in one game
SECONDS_RANGE = (10, 120)        # time to answer one question
GAME_LIFETIME = 4 * 3600         # a finished or forgotten game is cleared after this
BASE_POINTS, SPEED_POINTS = 500, 500
HARD_PERCENT = 35                # a question fewer than this share of players got right is "hard"


class Phase(StrEnum):
    LOBBY = "lobby"          # students join; the code is on the board
    QUESTION = "question"    # a question is open
    REVEAL = "reveal"        # the right answer and the leaderboard
    FINISHED = "finished"


@dataclass(frozen=True)
class LiveQuestion:
    question: str
    options: tuple[str, ...]
    answer_index: int
    explanation: str = ""


@dataclass(frozen=True)
class Answer:
    choice: int
    correct: bool
    points: int
    seconds: float | None = None  # time taken to answer


@dataclass
class Player:
    id: str
    name: str
    token_digest: str
    student_id: str | None = None
    score: int = 0
    answers: dict[int, Answer] = field(default_factory=dict)  # by question number

    @property
    def correct(self) -> int:
        return sum(a.correct for a in list(self.answers.values()))


@dataclass(frozen=True)
class Standing:
    rank: int
    player: Player


@dataclass
class LiveGame:
    id: str
    code: str
    class_section_id: str
    class_label: str
    unit_id: str
    unit_label: str
    host_staff_id: str
    questions: list[LiveQuestion]
    seconds: int
    created_at: float
    phase: Phase = Phase.LOBBY
    index: int = -1              # the question open or just shown
    opened_at: float = 0.0
    now: float = 0.0             # the time of the last look at the game
    players: dict[str, Player] = field(default_factory=dict)
    started_at: float = 0.0      # when the first question opened
    ended_early: bool = False    # the teacher ended it before the last question

    def __post_init__(self) -> None:
        low, high = QUESTION_COUNTS
        if not low <= len(self.questions) <= high:
            raise ValidationFailed(f"A live quiz has {low}-{high} questions")
        if not SECONDS_RANGE[0] <= self.seconds <= SECONDS_RANGE[1]:
            raise ValidationFailed(f"Give {SECONDS_RANGE[0]}-{SECONDS_RANGE[1]} seconds per question")
        self.now = self.now or self.created_at

    # ------------------------------------------------------------------ time

    def tick(self, now: float) -> None:
        """Close the open question when time is up or everybody has answered."""
        self.now = now
        if self.phase == Phase.QUESTION and (self.seconds_left() == 0 or self.everyone_answered()):
            self.phase = Phase.REVEAL

    def time_left(self) -> float:
        if self.phase != Phase.QUESTION:
            return 0.0
        return max(0.0, self.opened_at + self.seconds - self.now)

    def seconds_left(self) -> int:
        """Whole seconds, rounded up: the clock shows 1 until time is really up."""
        return int(self.time_left() + 0.999)

    def expired(self, now: float) -> bool:
        return now - self.created_at > GAME_LIFETIME

    @property
    def active(self) -> bool:
        return self.phase != Phase.FINISHED

    # --------------------------------------------------------------- players

    def join(self, player: Player) -> Player:
        """Add a player; a signed-in student who joins again gets their place back."""
        if self.phase == Phase.FINISHED:
            raise Conflict("This quiz has finished")
        if player.student_id:
            again = next((p for p in self.player_list() if p.student_id == player.student_id), None)
            if again:
                again.token_digest = player.token_digest
                return again
        name = " ".join((player.name or "").split())
        if not 2 <= len(name) <= 20:
            raise ValidationFailed("Your name must be 2-20 letters")
        if any(p.name.casefold() == name.casefold() for p in self.player_list()):
            raise Conflict("Someone already uses that name. Add a letter or a number.")
        if len(self.players) >= MAX_PLAYERS:
            raise Conflict(f"This quiz is full ({MAX_PLAYERS} players)")
        player.name = name
        self.players[player.id] = player
        return player

    def player_list(self) -> list[Player]:
        return list(self.players.values())

    def everyone_answered(self) -> bool:
        players = self.player_list()
        return bool(players) and all(self.index in p.answers for p in players)

    def answered(self) -> int:
        return sum(self.index in p.answers for p in self.player_list())

    # --------------------------------------------------------------- the host

    def advance(self, now: float) -> None:
        """The teacher's one button: start, show the answer now, or go on."""
        self.tick(now)
        if self.phase == Phase.LOBBY:
            if not self.players:
                raise ValidationFailed("Wait until at least one student has joined")
            self._open(0, now)
        elif self.phase == Phase.QUESTION:
            self.phase = Phase.REVEAL
        elif self.phase == Phase.REVEAL:
            if self.index + 1 < len(self.questions):
                self._open(self.index + 1, now)
            else:
                self.phase = Phase.FINISHED
        else:
            raise Conflict("This quiz has finished")

    def finish(self) -> None:
        if self.phase != Phase.FINISHED and (self.phase != Phase.REVEAL or self.index + 1 < len(self.questions)):
            self.ended_early = True
        self.phase = Phase.FINISHED

    def _open(self, index: int, now: float) -> None:
        if index == 0:
            self.started_at = now
        self.index, self.opened_at, self.now, self.phase = index, now, now, Phase.QUESTION

    # ----------------------------------------------------------- the players

    def answer(self, player: Player, index: int, choice: int, now: float) -> Answer:
        self.tick(now)
        if self.phase != Phase.QUESTION or index != self.index:
            raise Conflict("Too late: this question is closed")
        if index in player.answers:
            raise Conflict("You already answered this question")
        question = self.questions[index]
        if not 0 <= choice < len(question.options):
            raise ValidationFailed("Choose one of the answers")
        correct = choice == question.answer_index
        left = max(0.0, self.opened_at + self.seconds - now) / self.seconds
        result = Answer(choice, correct, round(BASE_POINTS + SPEED_POINTS * left) if correct else 0,
                        round(max(0.0, now - self.opened_at), 2))
        player.answers[index] = result
        player.score += result.points
        self.tick(now)  # the last answer closes the question at once
        return result

    # ---------------------------------------------------------------- results

    @property
    def question(self) -> LiveQuestion | None:
        return self.questions[self.index] if 0 <= self.index < len(self.questions) else None

    def choice_counts(self) -> list[int]:
        question = self.question
        counts = [0] * (len(question.options) if question else 0)
        for p in self.player_list():
            a = p.answers.get(self.index)
            if a is not None:
                counts[a.choice] += 1
        return counts

    def standings(self) -> list[Standing]:
        """Highest score first; equal scores share a place."""
        ordered = sorted(self.player_list(), key=lambda p: (-p.score, p.name.casefold()))
        out: list[Standing] = []
        for i, p in enumerate(ordered):
            rank = out[-1].rank if out and out[-1].player.score == p.score else i + 1
            out.append(Standing(rank, p))
        return out

    def rank_of(self, player: Player) -> int:
        return next((s.rank for s in self.standings() if s.player.id == player.id), 0)

    @property
    def asked(self) -> int:
        """Questions that were opened (all of them, unless the teacher ended early)."""
        return self.index + 1

    def result(self, finished_at: float) -> GameResult:
        """What is kept once the game is over: the questions asked and every player's answers."""
        asked = self.asked
        players = tuple(
            PlayerResult(s.player.id, s.player.student_id, s.player.name, s.player.score, s.rank, s.player.correct,
                         tuple((no, a) for no, a in sorted(s.player.answers.items()) if no < asked))
            for s in self.standings())
        return GameResult(self.id, self.class_section_id, self.class_label, self.unit_id, self.unit_label,
                          self.host_staff_id, self.seconds, self.started_at or self.created_at, finished_at,
                          self.ended_early, tuple(self.questions[:asked]), players)


# --------------------------------------------------------------------- kept results


@dataclass(frozen=True)
class PlayerResult:
    player_id: str
    student_id: str | None       # None: joined without signing in
    name: str
    points: int
    rank: int
    correct: int
    answers: tuple[tuple[int, Answer], ...]  # (question number, answer); unanswered questions are left out

    def answer(self, question_no: int) -> Answer | None:
        return next((a for no, a in self.answers if no == question_no), None)


@dataclass(frozen=True)
class PlayedGame:
    """One finished live quiz in a student's own history."""

    id: str
    title: str                   # the unit, as the board showed it
    finished_at: float
    correct: int
    asked: int


@dataclass(frozen=True)
class GameResult:
    """A finished live quiz as it is stored: the questions asked and every player's result."""

    id: str
    class_section_id: str
    class_label: str
    unit_id: str
    unit_label: str
    host_staff_id: str | None
    seconds: int
    started_at: float
    finished_at: float
    ended_early: bool
    questions: tuple[LiveQuestion, ...]
    players: tuple[PlayerResult, ...]    # by rank

    @property
    def asked(self) -> int:
        return len(self.questions)

    def player_of(self, student_id: str) -> PlayerResult | None:
        return next((p for p in self.players if p.student_id == student_id), None)

    def podium(self) -> tuple[PlayerResult, ...]:
        return tuple(p for p in self.players if p.rank <= 3)[:3]

    def percent_correct(self, question_no: int) -> int | None:
        """Of all players in the game (no answer counts as wrong), like a quiz-show report."""
        if not self.players:
            return None
        right = sum(bool((a := p.answer(question_no)) and a.correct) for p in self.players)
        return round(100 * right / len(self.players))

    def hard(self, question_no: int) -> bool:
        percent = self.percent_correct(question_no)
        return percent is not None and percent < HARD_PERCENT

    def average_percent(self) -> int | None:
        if not self.players or not self.asked:
            return None
        return round(100 * sum(p.correct for p in self.players) / (self.asked * len(self.players)))
