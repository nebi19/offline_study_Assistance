"""Reading the audit log: who changed what, and when."""

from __future__ import annotations

from ...domain.school.entities import Staff
from ...domain.school.roles import Permission
from ..ports import AuditEntry
from .context import SchoolContext, require


class AuditService:
    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    def recent(self, actor: Staff, limit: int = 100, before_id: int | None = None) -> list[AuditEntry]:
        require(actor, Permission.AUDIT_VIEW)
        return list(self.ctx.audit.recent(min(max(limit, 1), 500), before_id))
