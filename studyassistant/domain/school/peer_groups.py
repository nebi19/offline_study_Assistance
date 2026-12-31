"""1-to-5 peer groups: one leader and up to five classmates who study together.

Groups are mixed: the strongest students lead, one per group, and the rest
are dealt out in a snake that starts with the group of the weakest leader
(3, 2, 1, 1, 2, 3, …), so every group gets a share of strong and weaker
students and the groups are as even in size as possible.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

GROUP_SIZE = 6            # the leader and five
MIN_STUDENTS = 2


@dataclass(frozen=True)
class Ranked:
    student_id: str
    strength: tuple       # higher is stronger; compared as a tuple


def make_groups(students: list[Ranked], size: int = GROUP_SIZE) -> list[tuple[str, list[str]]]:
    """(leader, members) per group; members do not include the leader."""
    if len(students) < MIN_STUDENTS:
        return []
    ranked = sorted(students, key=lambda s: s.strength, reverse=True)
    count = math.ceil(len(ranked) / size)
    leaders, rest = ranked[:count], ranked[count:]
    members: list[list[str]] = [[] for _ in range(count)]
    for i, s in enumerate(rest):
        lap, pos = divmod(i, count)
        members[count - 1 - pos if lap % 2 == 0 else pos].append(s.student_id)
    return [(leader.student_id, members[i]) for i, leader in enumerate(leaders)]


@dataclass(frozen=True)
class PeerGroup:
    id: str
    class_section_id: str
    number: int
    leader_id: str | None
    member_ids: tuple[str, ...]      # the leader included
