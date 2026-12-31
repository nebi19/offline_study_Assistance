"""The one-time setup code: the only way to create a school's first admin.

Until the school is set up, the server makes a random code, prints it in its
console and writes it to ``setup-code.txt`` next to the database (readable by
the computer's owner only). The setup page asks for it, so only whoever runs
the server can become the first admin, wherever the request comes from (a
reverse proxy included). After setup the file is deleted and the code no
longer works. Wrong codes are counted; after too many the code is replaced.
"""

from __future__ import annotations

import hmac
import logging
import os
import secrets
import threading
from pathlib import Path

log = logging.getLogger("studyassistant.setup")

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # no 0/O or 1/I to misread
MAX_WRONG = 10


class SetupCode:
    def __init__(self, path: Path | None) -> None:
        self.path = path            # None: kept in memory only (tests, in-memory databases)
        self._code = ""
        self._wrong = 0
        self._lock = threading.Lock()

    def issue(self) -> str:
        """The current code, making (and announcing) one if there is none yet."""
        with self._lock:
            if not self._code and self.path and self.path.is_file():
                self._code = self.path.read_text(encoding="utf-8").strip()
            if not self._code:
                self._new()
            return self._code

    def check(self, given: str) -> bool:
        code = self.issue()
        given = "".join(ch for ch in (given or "").upper() if ch.isalnum())
        with self._lock:
            if given and hmac.compare_digest(given.encode(), code.replace("-", "").encode()):
                return True
            self._wrong += 1
            if self._wrong >= MAX_WRONG:   # someone is guessing: the old code stops working
                self._new()
            return False

    def discard(self) -> None:
        with self._lock:
            self._code, self._wrong = "", 0
            if self.path:
                self.path.unlink(missing_ok=True)

    def _new(self) -> None:
        raw = "".join(secrets.choice(ALPHABET) for _ in range(12))
        self._code, self._wrong = "-".join(raw[i:i + 4] for i in range(0, 12, 4)), 0
        where = ""
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(self._code + "\n")
            where = f" (also saved in {self.path})"
        message = f"First-time setup code: {self._code}{where}. Type it on the setup page to create the school's admin."
        log.warning(message)   # shown in the server window and its log file
