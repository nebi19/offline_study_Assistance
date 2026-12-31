"""Live class quizzes kept in memory: they last one lesson, and a restart simply ends them."""

from __future__ import annotations

import threading

from ..domain.school.live_quiz import LiveGame


class InMemoryLiveGames:
    def __init__(self) -> None:
        self._games: dict[str, LiveGame] = {}
        self._lock = threading.Lock()

    def add(self, game: LiveGame) -> None:
        with self._lock:
            self._games[game.id] = game

    def get(self, game_id: str) -> LiveGame | None:
        return self._games.get(game_id)

    def by_code(self, code: str) -> LiveGame | None:
        return next((g for g in self.all() if g.code == code and g.active), None)

    def all(self) -> list[LiveGame]:
        with self._lock:
            return list(self._games.values())

    def remove(self, game_id: str) -> None:
        with self._lock:
            self._games.pop(game_id, None)
