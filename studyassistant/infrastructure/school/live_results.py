"""Finished live class quizzes in SQLite (the games themselves are played in memory)."""

from __future__ import annotations

import json
import sqlite3

from ...domain.school.live_quiz import Answer, GameResult, LiveQuestion, PlayedGame, PlayerResult
from ..db.engine import SQLiteEngine


class SqlLiveResultRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def save(self, r: GameResult) -> bool:
        questions = [{"question": q.question, "options": list(q.options), "answer_index": q.answer_index,
                      "explanation": q.explanation} for q in r.questions]
        with self.db.transaction():
            saved = self.db.execute(
                """INSERT OR IGNORE INTO live_game_results (id, class_section_id, host_staff_id, class_label, unit_id,
                       unit_label, seconds, started_at, finished_at, ended_early, questions_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (r.id, r.class_section_id, r.host_staff_id, r.class_label, r.unit_id, r.unit_label, r.seconds,
                 r.started_at, r.finished_at, int(r.ended_early), json.dumps(questions, ensure_ascii=False)),
            ).rowcount == 1
            if not saved:
                return False
            self.db.executemany(
                """INSERT INTO live_game_players (game_id, player_id, student_id, name, points, rank, correct)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                [(r.id, p.player_id, p.student_id, p.name, p.points, p.rank, p.correct) for p in r.players])
            self.db.executemany(
                """INSERT INTO live_game_answers (game_id, player_id, question_no, choice, correct, points, seconds)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                [(r.id, p.player_id, no, a.choice, int(a.correct), a.points, a.seconds)
                 for p in r.players for no, a in p.answers])
        return True

    def get(self, game_id: str) -> GameResult | None:
        found = self._load("WHERE g.id = ?", (game_id,))
        return found[0] if found else None

    def for_class(self, class_section_id: str, limit: int = 50) -> list[GameResult]:
        return self._load("WHERE g.class_section_id = ?", (class_section_id,), limit)

    def played_by(self, student_id: str) -> list[PlayedGame]:
        rows = self.db.fetch_all(
            """SELECT g.id, g.unit_label, g.finished_at, p.correct, json_array_length(g.questions_json) AS asked
               FROM live_game_players p JOIN live_game_results g ON g.id = p.game_id
               WHERE p.student_id = ? ORDER BY g.finished_at DESC, g.id""", (student_id,))
        return [PlayedGame(r["id"], r["unit_label"], r["finished_at"], r["correct"], r["asked"]) for r in rows]

    # ----------------------------------------------------------------- helpers

    def _load(self, where: str, params: tuple, limit: int = 1) -> list[GameResult]:
        games = self.db.fetch_all(
            f"SELECT g.* FROM live_game_results g {where} ORDER BY g.finished_at DESC, g.id LIMIT ?", (*params, limit))
        if not games:
            return []
        ids = [g["id"] for g in games]
        marks = ",".join("?" * len(ids))
        answers: dict[tuple[str, str], list[tuple[int, Answer]]] = {}
        for a in self.db.fetch_all(
                f"SELECT * FROM live_game_answers WHERE game_id IN ({marks}) ORDER BY question_no", tuple(ids)):
            answers.setdefault((a["game_id"], a["player_id"]), []).append(
                (a["question_no"], Answer(a["choice"], bool(a["correct"]), a["points"], a["seconds"])))
        players: dict[str, list[PlayerResult]] = {}
        for p in self.db.fetch_all(
                f"SELECT * FROM live_game_players WHERE game_id IN ({marks}) ORDER BY rank, name", tuple(ids)):
            players.setdefault(p["game_id"], []).append(PlayerResult(
                p["player_id"], p["student_id"], p["name"], p["points"], p["rank"], p["correct"],
                tuple(answers.get((p["game_id"], p["player_id"]), ()))))
        return [_game(g, players.get(g["id"], [])) for g in games]


def _game(g: sqlite3.Row, players: list[PlayerResult]) -> GameResult:
    questions = tuple(LiveQuestion(q["question"], tuple(q["options"]), q["answer_index"], q.get("explanation", ""))
                      for q in json.loads(g["questions_json"]))
    return GameResult(g["id"], g["class_section_id"], g["class_label"], g["unit_id"], g["unit_label"],
                      g["host_staff_id"], g["seconds"], g["started_at"], g["finished_at"], bool(g["ended_early"]),
                      questions, tuple(players))
