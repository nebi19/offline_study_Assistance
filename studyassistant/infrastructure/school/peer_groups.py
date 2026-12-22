"""1-to-5 peer groups in SQLite (migration 0016)."""

from __future__ import annotations

from ...domain.school.peer_groups import PeerGroup
from ..db.engine import SQLiteEngine


class SqlPeerGroupRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def replace(self, class_section_id: str, groups: list[PeerGroup], created_by: str, at: float) -> None:
        self.db.execute("DELETE FROM peer_groups WHERE class_section_id = ?", (class_section_id,))
        self.db.execute("DELETE FROM peer_group_members WHERE class_section_id = ?", (class_section_id,))
        for g in groups:
            self.db.execute(
                """INSERT INTO peer_groups (id, class_section_id, number, leader_student_id, created_by, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""", (g.id, class_section_id, g.number, g.leader_id, created_by, at))
            self.db.executemany(
                "INSERT INTO peer_group_members (group_id, class_section_id, student_id) VALUES (?, ?, ?)",
                [(g.id, class_section_id, sid) for sid in g.member_ids])

    def list(self, class_section_id: str) -> list[PeerGroup]:
        rows = self.db.fetch_all("SELECT * FROM peer_groups WHERE class_section_id = ? ORDER BY number", (class_section_id,))
        members: dict[str, list[str]] = {}
        for r in self.db.fetch_all("SELECT group_id, student_id FROM peer_group_members WHERE class_section_id = ?",
                                   (class_section_id,)):
            members.setdefault(r[0], []).append(r[1])
        return [PeerGroup(r["id"], r["class_section_id"], r["number"], r["leader_student_id"], tuple(members.get(r["id"], ())))
                for r in rows]

    def get(self, group_id: str) -> PeerGroup | None:
        row = self.db.fetch_one("SELECT class_section_id FROM peer_groups WHERE id = ?", (group_id,))
        return next((g for g in self.list(row[0]) if g.id == group_id), None) if row else None

    def move(self, class_section_id: str, student_id: str, group_id: str) -> None:
        self.db.execute(
            "UPDATE peer_groups SET leader_student_id = NULL WHERE class_section_id = ? AND leader_student_id = ?",
            (class_section_id, student_id))
        self.db.execute(
            """INSERT INTO peer_group_members (group_id, class_section_id, student_id) VALUES (?, ?, ?)
               ON CONFLICT (class_section_id, student_id) DO UPDATE SET group_id = excluded.group_id""",
            (group_id, class_section_id, student_id))

    def set_leader(self, group_id: str, student_id: str | None) -> None:
        self.db.execute("UPDATE peer_groups SET leader_student_id = ? WHERE id = ?", (student_id, group_id))
