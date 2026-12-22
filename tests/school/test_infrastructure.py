"""Database migrations, transactions and password hashing."""

import sqlite3

import pytest

from studyassistant.db import Database
from studyassistant.infrastructure.db.engine import SQLiteEngine
from studyassistant.infrastructure.db.migrations import migration_files
from studyassistant.infrastructure.security import ScryptPasswordHasher, SecureTokens

LEGACY_SCHEMA = """
CREATE TABLE questions (id INTEGER PRIMARY KEY, asked_at REAL NOT NULL, unit_id TEXT NOT NULL,
    question TEXT NOT NULL, language TEXT NOT NULL, answered INTEGER NOT NULL);
CREATE TABLE hidden_units (unit_id TEXT PRIMARY KEY);
"""


def test_a_database_from_before_migrations_is_upgraded_in_place(tmp_path):
    path = tmp_path / "assistant.db"
    with sqlite3.connect(path) as conn:
        conn.executescript(LEGACY_SCHEMA)
        conn.execute("INSERT INTO questions VALUES (1, 0, 'g7-math:u1', 'What is a set?', 'en', 1)")
        conn.execute("INSERT INTO hidden_units VALUES ('g7-math:u2')")
    db = Database(path)
    assert db.unit_stats()["g7-math:u1"]["questions"] == 1
    assert db.hidden_units() == {"g7-math:u2"}
    versions = [r[0] for r in db.engine.fetch_all("SELECT version FROM schema_migrations ORDER BY version")]
    assert versions == [v for v, _ in migration_files()]
    db.engine.close()
    # Opening again applies nothing twice.
    again = SQLiteEngine(path)
    assert again.fetch_one("SELECT COUNT(*) FROM schema_migrations")[0] == len(versions)


def test_an_update_backs_up_the_database_before_changing_it(tmp_path, monkeypatch):
    from studyassistant.infrastructure.db import migrations

    path = tmp_path / "assistant.db"
    every = migrations.migration_files()
    monkeypatch.setattr(migrations, "migration_files", lambda: every[:-1])   # the version the school had
    SQLiteEngine(path).close()
    assert not (tmp_path / "backups").exists()                                # a new install has nothing to keep
    monkeypatch.setattr(migrations, "migration_files", lambda: every)         # the update
    db = SQLiteEngine(path)
    [copy] = list((tmp_path / "backups").glob("school-*-before-upgrade.db"))
    with sqlite3.connect(copy) as old:
        assert old.execute("SELECT MAX(version) FROM schema_migrations").fetchone()[0] == every[-2][0]
    assert db.fetch_one("SELECT MAX(version) FROM schema_migrations")[0] == every[-1][0]
    db.close()
    SQLiteEngine(path).close()                                                # nothing new: no new copy
    assert len(list((tmp_path / "backups").glob("*.db"))) == 1


def test_transactions_roll_back_together():
    db = SQLiteEngine(":memory:")
    with pytest.raises(RuntimeError):
        with db.transaction():
            db.execute("INSERT INTO hidden_units (unit_id) VALUES ('a')")
            with db.transaction():  # nested: joins the outer transaction
                db.execute("INSERT INTO hidden_units (unit_id) VALUES ('b')")
            raise RuntimeError("boom")
    assert db.fetch_one("SELECT COUNT(*) FROM hidden_units")[0] == 0


def test_foreign_keys_are_enforced():
    db = SQLiteEngine(":memory:")
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO terms (id, academic_year_id, sequence, name, starts_on, ends_on) "
                   "VALUES ('t', 'missing', 1, 'S1', '2026-09-11', '2027-01-01')")


def test_scrypt_hashes_are_salted_and_verified():
    hasher = ScryptPasswordHasher()
    first, second = hasher.hash("director-pass"), hasher.hash("director-pass")
    assert first != second and first.startswith("scrypt$")
    assert hasher.verify("director-pass", first)
    assert not hasher.verify("Director-pass", first)
    assert not hasher.verify("anything", "")
    assert not hasher.verify("anything", "md5$abc")


def test_tokens_are_random_and_stored_hashed():
    tokens = SecureTokens()
    token = tokens.new_token()
    assert len(token) >= 40 and token != tokens.new_token()
    assert tokens.digest(token) != token and len(tokens.digest(token)) == 64


def test_reads_are_never_cut_short_by_another_threads_commit(tmp_path):
    """Requests share one connection. A read must return its rows even while
    other threads commit (this once signed a valid staff session out)."""
    import threading

    from studyassistant.infrastructure.db.engine import SQLiteEngine

    engine = SQLiteEngine(tmp_path / "school.db")
    engine.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, v TEXT)")
    engine.execute("INSERT INTO t (id, v) VALUES (1, 'kept')")
    misses, stop = [], threading.Event()

    def write():
        while not stop.is_set():
            with engine.transaction():
                engine.execute("INSERT INTO t (v) VALUES ('x')")

    def read():
        for _ in range(400):
            row = engine.fetch_one("SELECT v FROM t WHERE id = 1")
            if row is None or row["v"] != "kept":
                misses.append(row)

    writers = [threading.Thread(target=write) for _ in range(2)]
    readers = [threading.Thread(target=read) for _ in range(4)]
    for th in writers + readers:
        th.start()
    for th in readers:
        th.join()
    stop.set()
    for th in writers:
        th.join()
    engine.close()
    assert misses == []
