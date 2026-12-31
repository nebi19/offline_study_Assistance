"""A plain table to export; the infrastructure layer turns it into Excel or CSV."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Sheet:
    name: str
    headers: list[str]
    rows: list[list[object]] = field(default_factory=list)  # text, numbers or None (empty)
