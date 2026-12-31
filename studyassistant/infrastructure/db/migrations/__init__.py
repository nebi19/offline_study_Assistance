"""Numbered schema migrations: ``0001_name.sql``, ``0002_name.sql``, ...

Each file runs once, in order, inside a transaction, and is recorded in
``schema_migrations``. Schools keep their database across software updates,
so a migration must never be edited after it has shipped: add a new file.
"""

from __future__ import annotations

import re
import sqlite3
import time
from pathlib import Path

MIGRATIONS_DIR = Path(__file__).parent
_NAME = re.compile(r"^(\d{4})_[a-z0-9_]+\.sql$")


def migration_files() -> list[tuple[int, Path]]:
    found = []
    for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
        match = _NAME.match(path.name)
        if not match:
            raise RuntimeError(f"Badly named migration: {path.name}")
        found.append((int(match[1]), path))
    versions = [v for v, _ in found]
    if versions != list(range(1, len(versions) + 1)):
        raise RuntimeError(f"Migrations must be numbered 0001, 0002, ... without gaps: {versions}")
    return found


def pending_migrations(conn: sqlite3.Connection) -> tuple[list[int], bool]:
    """Versions not applied yet, and whether the database already had a schema (an upgrade, not a new install)."""
    has_table = conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'schema_migrations'").fetchone()
    done = {row[0] for row in conn.execute("SELECT version FROM schema_migrations")} if has_table else set()
    return [v for v, _ in migration_files() if v not in done], bool(done)


def apply_migrations(conn: sqlite3.Connection) -> list[int]:
    """Bring the schema up to date. Returns the versions that were applied."""
    conn.execute(
        """CREATE TABLE IF NOT EXISTS schema_migrations (
               version INTEGER PRIMARY KEY,
               name TEXT NOT NULL,
               applied_at REAL NOT NULL
           )"""
    )
    done = {row[0] for row in conn.execute("SELECT version FROM schema_migrations")}
    applied = []
    for version, path in migration_files():
        if version in done:
            continue
        sql = path.read_text(encoding="utf-8")
        # executescript() commits first, so the transaction is written into the script.
        conn.executescript(
            "BEGIN;\n"
            + sql
            + f"\nINSERT INTO schema_migrations (version, name, applied_at) VALUES ({version}, '{path.stem}', {time.time()});"
            + "\nCOMMIT;"
        )
        applied.append(version)
    return applied
