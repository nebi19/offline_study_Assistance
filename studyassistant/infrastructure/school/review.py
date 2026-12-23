"""Review cards, and the recorded answers they are made from (SQLite)."""

from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import date

from ...domain.school.review import Answered, Card, CardKind, question_key
from ..db.engine import SQLiteEngine


class SqlReviewRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def cards(self, student_id: str) -> list[Card]:
        rows = self.db.fetch_all("SELECT * FROM review_cards WHERE student_id = ?", (student_id,))
        return [Card(r["id"], r["student_id"], CardKind(r["kind"]), r["key"], r["unit_id"], r["section_id"],
                     json.loads(r["content_json"]), r["step"], date.fromisoformat(r["due_on"]) if r["due_on"] else None,
                     r["answered_at"]) for r in rows]

    def save(self, c: Card) -> None:
        self.db.execute(
            """INSERT INTO review_cards (id, student_id, kind, key, unit_id, section_id, content_json, step, due_on, answered_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT (id) DO UPDATE SET step = excluded.step, due_on = excluded.due_on, answered_at = excluded.answered_at""",
            (c.id, c.student_id, str(c.kind), c.key, c.unit_id, c.section_id, json.dumps(c.content, ensure_ascii=False), c.step,
             c.due_on.isoformat() if c.due_on else None, c.answered_at))

    def answered(self, student_id: str) -> list[Answered]:
        return [*self._exercises(student_id), *self._quizzes(student_id), *self._daily(student_id), *self._live(student_id)]

    def _exercises(self, student_id: str) -> Iterator[Answered]:
        # exercise_json is only kept when the answer was surely wrong; a "wrong" without it came from the AI alone.
        for r in self.db.fetch_all(
            """SELECT exercise_key, unit_id, section_id, correct, checked_at, exercise_json FROM exercise_attempts
               WHERE student_id = ? AND exercise_key IS NOT NULL AND (correct = 1 OR (correct = 0 AND exercise_json IS NOT NULL))""",
            (student_id,)):
            content = _loaded(r["exercise_json"], dict) or {}
            yield Answered(CardKind.EXERCISE, r["exercise_key"], r["unit_id"], r["section_id"], bool(r["correct"]), r["checked_at"],
                           content if content.get("question") else {})

    def _quizzes(self, student_id: str) -> Iterator[Answered]:
        for r in self.db.fetch_all(
            """SELECT q.unit_id, w.section_id, w.correct, a.submitted_at, json_extract(q.questions_json, '$[' || w.position || ']') AS question
               FROM quiz_answers w JOIN quiz_attempts a ON a.id = w.attempt_id JOIN quizzes q ON q.id = a.quiz_id
               WHERE a.student_id = ?""", (student_id,)):
            yield from _question(r["question"], r["unit_id"], r["section_id"], r["correct"], r["submitted_at"])

    def _daily(self, student_id: str) -> Iterator[Answered]:
        for r in self.db.fetch_all(
            """SELECT p.problem_json, a.correct, a.answered_at FROM daily_answers a JOIN daily_problems p ON p.id = a.problem_id
               WHERE a.student_id = ?""", (student_id,)):
            yield from _question(r["problem_json"], None, None, r["correct"], r["answered_at"])

    def _live(self, student_id: str) -> Iterator[Answered]:
        for r in self.db.fetch_all(
            """SELECT g.unit_id, a.correct, g.finished_at, json_extract(g.questions_json, '$[' || a.question_no || ']') AS question
               FROM live_game_answers a JOIN live_game_players p ON p.game_id = a.game_id AND p.player_id = a.player_id
               JOIN live_game_results g ON g.id = a.game_id WHERE p.student_id = ?""", (student_id,)):
            yield from _question(r["question"], r["unit_id"], None, r["correct"], r["finished_at"])


def _question(text: str | None, unit_id: str | None, section_id: str | None, correct: int, at: float) -> Iterator[Answered]:
    q = _loaded(text, dict)
    if not q or not q.get("question") or not q.get("options") or not (unit_id or q.get("unit_id")):
        return
    if not 0 <= q.get("answer_index", -1) < len(q["options"]):
        return
    yield Answered(CardKind.QUESTION, question_key(q["question"], q["options"]), unit_id or q["unit_id"], section_id, bool(correct), at,
                   {k: q.get(k) for k in ("question", "options", "answer_index", "explanation")})


def _loaded(text: str | None, kind: type):
    try:
        value = json.loads(text) if text else None
    except ValueError:
        return None
    return value if isinstance(value, kind) else None
