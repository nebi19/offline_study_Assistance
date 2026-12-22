"""First-run setup: the school profile and the first administrator account."""

from __future__ import annotations

from dataclasses import dataclass

from ...domain.errors import Conflict
from ...domain.school.entities import School, SchoolType, Staff, validate_password
from ...domain.school.roles import Role
from .context import SchoolContext


@dataclass(frozen=True)
class SchoolProfile:
    name_en: str
    school_type: SchoolType
    name_am: str = ""
    national_id: str = ""
    region: str = ""
    zone: str = ""
    woreda: str = ""
    phone: str = ""


@dataclass(frozen=True)
class FirstAdmin:
    full_name: str
    username: str
    password: str


class SetupService:
    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    def is_configured(self) -> bool:
        return self.ctx.schools.get() is not None

    def run(self, profile: SchoolProfile, admin: FirstAdmin) -> tuple[School, Staff]:
        """Create the school and its first admin. Allowed once."""
        ctx = self.ctx
        validate_password(admin.password)
        school = School(id=ctx.ids.new_id(), **profile.__dict__)
        # A private tutor is director and teacher at once: directors alone may not enter marks.
        roles = {Role.ADMIN, Role.TEACHER, Role.HOMEROOM} if profile.school_type == SchoolType.TUTOR else {Role.ADMIN}
        staff = Staff(id=ctx.ids.new_id(), full_name=admin.full_name, username=admin.username, roles=frozenset(roles))
        with ctx.tx.transaction():
            if self.is_configured():
                raise Conflict("This school is already set up")
            if ctx.staff.by_username(staff.username):
                raise Conflict(f"The username {staff.username!r} is taken")
            ctx.schools.save(school)
            ctx.staff.add(staff, ctx.hasher.hash(admin.password))
            ctx.log(None, "school.setup", "school", school.id, name=school.name_en, admin=staff.username)
        return school, staff
