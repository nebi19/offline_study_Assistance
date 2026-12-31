"""1-to-5 peer groups, made from the mastery grid.

The teacher makes the groups with one press: the strongest students lead,
and each group gets a mix (see domain/school/peer_groups.py). The teacher
can then move students and change leaders. Students see their group on their
page; a leader also sees the units each member is struggling with, so they
know what to help with.
"""

from __future__ import annotations

from dataclasses import dataclass

from ...domain.errors import NotFound, ValidationFailed
from ...domain.school.entities import ClassSection, Staff
from ...domain.school.learning import CatalogUnit
from ...domain.school.mastery import Evidence, Level
from ...domain.school.peer_groups import PeerGroup, Ranked, make_groups
from ...domain.school.roles import Permission
from ...domain.school.students import EnrolledStudent
from .context import SchoolContext
from .mastery import MasteryService
from .students import Learner


@dataclass(frozen=True)
class GroupMember:
    enrolled: EnrolledStudent
    mastered: int
    struggling: list[CatalogUnit]     # units to help with


@dataclass(frozen=True)
class GroupView:
    group: PeerGroup
    leader: GroupMember | None
    members: list[GroupMember]        # without the leader


@dataclass(frozen=True)
class MyGroup:
    number: int
    leader_name: str | None
    is_leader: bool
    members: list[GroupMember]        # everyone but me; units only when I lead
    leader_id: str | None = None


def strength(cells: list[Evidence]) -> tuple:
    """Units mastered, then right answers overall, then how much was answered."""
    answered = sum(c.answered for c in cells)
    right = sum(c.right for c in cells)
    return (sum(1 for c in cells if c.level == Level.MASTERED), right / answered if answered >= 3 else 0.0, answered)


class PeerGroupService:
    def __init__(self, ctx: SchoolContext, mastery: MasteryService) -> None:
        self.ctx = ctx
        self.mastery = mastery

    def groups(self, actor: Staff, class_id: str) -> tuple[ClassSection, list[GroupView], list[GroupMember]]:
        """The class's groups, and students who are in none (new to the class since)."""
        section = self.ctx.require_class(actor, Permission.INSIGHTS_VIEW, class_id)
        members = self._members(actor, section.id)
        views, placed = [], set()
        for g in self.ctx.peer_groups.list(section.id):
            here = [members[sid] for sid in g.member_ids if sid in members]
            placed |= {m.enrolled.student.id for m in here}
            leader = members.get(g.leader_id) if g.leader_id in g.member_ids else None
            views.append(GroupView(g, leader, [m for m in here if m is not leader]))
        return section, views, [m for sid, m in members.items() if sid not in placed]

    def make(self, actor: Staff, class_id: str, size: int = 6) -> list[PeerGroup]:
        """New groups for the whole class, replacing any it had."""
        section = self.ctx.require_class(actor, Permission.UNITS_MANAGE, class_id)
        if not 3 <= size <= 8:
            raise ValidationFailed("A group has 3 to 8 students")
        grid = self.mastery.grid(actor, section.id)
        plan = make_groups([Ranked(r.enrolled.student.id, strength(r.cells)) for r in grid.rows], size)
        if not plan:
            raise ValidationFailed("A class needs at least 2 students to make groups")
        groups = [PeerGroup(self.ctx.ids.new_id(), section.id, n, leader, (leader, *rest))
                  for n, (leader, rest) in enumerate(plan, start=1)]
        with self.ctx.tx.transaction():
            self.ctx.peer_groups.replace(section.id, groups, actor.id, self.ctx.clock.now())
            self.ctx.log(actor, "peer_groups.made", "class_section", section.id, groups=len(groups))
        return groups

    def move(self, actor: Staff, class_id: str, student_id: str, group_id: str) -> None:
        section = self.ctx.require_class(actor, Permission.UNITS_MANAGE, class_id)
        group = self._group(section.id, group_id)
        if student_id not in {e.student.id for e in self.ctx.students.in_class(section.id)}:
            raise NotFound("Student not found in this class")
        if student_id in group.member_ids:
            return
        with self.ctx.tx.transaction():
            self.ctx.peer_groups.move(section.id, student_id, group.id)
            self.ctx.log(actor, "peer_groups.moved", "student", student_id, group=group.number)

    def set_leader(self, actor: Staff, class_id: str, group_id: str, student_id: str) -> None:
        section = self.ctx.require_class(actor, Permission.UNITS_MANAGE, class_id)
        group = self._group(section.id, group_id)
        if student_id not in group.member_ids:
            raise ValidationFailed("The leader must be in the group")
        with self.ctx.tx.transaction():
            self.ctx.peer_groups.set_leader(group.id, student_id)
            self.ctx.log(actor, "peer_groups.leader", "student", student_id, group=group.number)

    def clear(self, actor: Staff, class_id: str) -> None:
        section = self.ctx.require_class(actor, Permission.UNITS_MANAGE, class_id)
        with self.ctx.tx.transaction():
            self.ctx.peer_groups.replace(section.id, [], actor.id, self.ctx.clock.now())
            self.ctx.log(actor, "peer_groups.cleared", "class_section", section.id)

    # ------------------------------------------------------------- student

    def mine(self, learner: Learner | None) -> MyGroup | None:
        if learner is None or not learner.student_id:
            return None
        group = next((g for g in self.ctx.peer_groups.list(learner.class_section_id)
                      if learner.student_id in g.member_ids), None)
        if group is None:
            return None
        is_leader = group.leader_id == learner.student_id
        enrolled = {e.student.id: e for e in self.ctx.students.in_class(learner.class_section_id)}
        detail = self._members(None, learner.class_section_id) if is_leader else {}
        others = []
        for sid in group.member_ids:
            if sid == learner.student_id or sid not in enrolled:
                continue
            others.append(detail.get(sid) or GroupMember(enrolled[sid], 0, []))
        leader = enrolled.get(group.leader_id) if group.leader_id else None
        return MyGroup(group.number, leader.student.full_name if leader else None, is_leader, others, group.leader_id)

    # ------------------------------------------------------------- helpers

    def _members(self, actor: Staff | None, class_id: str) -> dict[str, GroupMember]:
        grid = self.mastery.build(class_id) if actor is None else self.mastery.grid(actor, class_id)
        return {r.enrolled.student.id: GroupMember(
                    r.enrolled, r.count(Level.MASTERED),
                    [u for u, c in zip(grid.units, r.cells) if c.level == Level.STRUGGLING])
                for r in grid.rows}

    def _group(self, class_id: str, group_id: str) -> PeerGroup:
        group = self.ctx.peer_groups.get(group_id)
        if group is None or group.class_section_id != class_id:
            raise NotFound("Group not found")
        return group
