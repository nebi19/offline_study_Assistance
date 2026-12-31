"""One SQLite database per school, shared by every repository.

SQLite fits the deployment: one school, one lab PC, no database server to run.
All access goes through this class so that:

* every connection setting (foreign keys, write-ahead log) is applied once,
* the schema is upgraded by numbered migrations when the app starts,
* use cases can group several writes into one transaction.

Repositories receive this object; nothing else opens the database file.
"""

from __future__ import annotations

import os
import sqlite3
import threading
import time
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path

from .migrations import apply_migrations, pending_migrations


KEEP_UPGRADE_BACKUPS = 5


class Result:
    """The outcome of one statement, fully read (works like a finished cursor)."""

    __slots__ = ("_rows", "_next", "rowcount", "lastrowid")

    def __init__(self, rows: list[sqlite3.Row], rowcount: int, lastrowid: int | None) -> None:
        self._rows = rows
        self._next = 0
        self.rowcount = rowcount
        self.lastrowid = lastrowid

    def fetchone(self) -> sqlite3.Row | None:
        if self._next >= len(self._rows):
            return None
        self._next += 1
        return self._rows[self._next - 1]

    def fetchall(self) -> list[sqlite3.Row]:
        rows, self._next = self._rows[self._next:], len(self._rows)
        return rows

    def __iter__(self) -> Iterator[sqlite3.Row]:
        return iter(self.fetchall())


class SQLiteEngine:
    def __init__(self, path: Path | str) -> None:
        self.path = str(path)
        in_memory = self.path == ":memory:"
        if not in_memory:
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        # One connection, guarded by a re-entrant lock: FastAPI runs sync routes
        # in a thread pool, and a transaction must not interleave with other writes.
        self._conn = sqlite3.connect(self.path, check_same_thread=False, isolation_level=None)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        self._depth = 0
        self._conn.execute("PRAGMA foreign_keys = ON")
        if not in_memory:
            # Survives power cuts better and lets reads run during writes.
            self._conn.execute("PRAGMA journal_mode = WAL")
            self._conn.execute("PRAGMA synchronous = NORMAL")
        with self._lock:
            if not in_memory:
                self._backup_before_upgrade()
            apply_migrations(self._conn)

    def _backup_before_upgrade(self) -> None:
        """A copy of the school's data before a software update changes its tables.

        It goes with the other backups, so the System page lists it and can restore it.
        """
        pending, existing = pending_migrations(self._conn)
        if not (pending and existing):
            return
        folder = Path(self.path).parent / "backups"
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        path = folder / f"school-{stamp}-before-upgrade.db"
        part = path.with_suffix(".part")
        with closing(sqlite3.connect(part)) as target:
            self._conn.backup(target)
        os.chmod(part, 0o600)
        part.replace(path)
        for old in sorted(folder.glob("school-*-before-upgrade.db"), reverse=True)[KEEP_UPGRADE_BACKUPS:]:
            old.unlink(missing_ok=True)

    # --------------------------------------------------------------- queries

    def execute(self, sql: str, params: tuple | dict = ()) -> Result:
        """Run one statement. Outside a transaction it is committed at once.

        The rows are read before the lock is released: requests share this one
        connection, and a commit from another thread must not cut a read short.
        """
        with self._lock:
            cursor = self._conn.execute(sql, params)
            return Result(cursor.fetchall(), cursor.rowcount, cursor.lastrowid)

    def executemany(self, sql: str, rows: list[tuple]) -> None:
        with self._lock, self.transaction():
            self._conn.executemany(sql, rows)

    def fetch_one(self, sql: str, params: tuple | dict = ()) -> sqlite3.Row | None:
        return self.execute(sql, params).fetchone()

    def fetch_all(self, sql: str, params: tuple | dict = ()) -> list[sqlite3.Row]:
        return self.execute(sql, params).fetchall()

    # ---------------------------------------------------------- transactions

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """All writes inside commit together, or none do. Nested calls join the outer one."""
        with self._lock:
            outer = self._depth == 0
            if outer:
                self._conn.execute("BEGIN IMMEDIATE")
            self._depth += 1
            try:
                yield
            except BaseException:
                self._depth -= 1
                if outer:
                    self._conn.execute("ROLLBACK")
                raise
            self._depth -= 1
            if outer:
                self._conn.execute("COMMIT")

    # ---------------------------------------------------- backup and restore

    def backup_to(self, path: Path | str) -> None:
        """A complete, consistent copy as one ordinary file, made while the app runs."""
        target = sqlite3.connect(str(path))
        try:
            with self._lock:
                self._conn.backup(target)
            target.execute("PRAGMA journal_mode = DELETE")  # one file, no -wal beside it
        finally:
            target.close()

    def restore_from(self, path: Path | str) -> None:
        """Replace all data with a (checked) backup, then upgrade its schema if it is older."""
        source = sqlite3.connect(f"{Path(path).resolve().as_uri()}?mode=ro", uri=True)
        try:
            with self._lock:
                if self._depth:
                    raise RuntimeError("cannot restore inside a transaction")
                source.backup(self._conn)
                if self.path != ":memory:":
                    self._conn.execute("PRAGMA journal_mode = WAL")
                apply_migrations(self._conn)
        finally:
            source.close()

    def close(self) -> None:
        with self._lock:
            self._conn.close()
