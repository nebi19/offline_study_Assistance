"""Staff accounts, roles and teaching assignments."""

from __future__ import annotations

from collections.abc import Iterable

from ...domain.errors import Conflict, NotFound, ValidationFailed
from ...domain.school.entities import Staff, TeachingAssignment, validate_password
from ...domain.school.roles import Permission, Role
from .context import SchoolContext, require


class StaffService:
    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    def create(self, actor: Staff, full_name: str, username: str, password: str, roles: Iterable[str]) -> Staff:
        require(actor, Permission.STAFF_MANAGE)
        validate_password(password)
        staff = Staff(
            id=self.ctx.ids.new_id(),
            full_name=full_name,
            username=username,
            roles=_roles(roles),
            # The admin chose this password: the person sets their own at first sign-in.
            must_change_password=True,
        )
        with self.ctx.tx.transaction():
            if self.ctx.staff.by_username(staff.username):
                raise Conflict(f"The username {staff.username!r} is taken")
            self.ctx.staff.add(staff, self.ctx.hasher.hash(password))
            self.ctx.log(actor, "staff.created", "staff", staff.id, username=staff.username, roles=sorted(staff.roles))
        return staff

    def list(self, actor: Staff) -> list[Staff]:
        require(actor, Permission.STAFF_MANAGE)
        return sorted(self.ctx.staff.list(), key=lambda s: (not s.active, s.full_name.lower()))

    def names(self) -> list[Staff]:
        """Everyone, to show who did something (names only; no account details leave the server)."""
        return self.ctx.staff.list()

    def get(self, actor: Staff, staff_id: str) -> Staff:
        require(actor, Permission.STAFF_MANAGE)
        return self._get(staff_id)

    def set_roles(self, actor: Staff, staff_id: str, roles: Iterable[str]) -> Staff:
        require(actor, Permission.STAFF_MANAGE)
        new_roles = _roles(roles)
        with self.ctx.tx.transaction():
            staff = self._get(staff_id)
            if Role.ADMIN in staff.roles and Role.ADMIN not in new_roles:
                self._keep_an_admin(staff)
            updated = Staff(staff.id, staff.full_name, staff.username, new_roles, staff.active, staff.must_change_password)
            self.ctx.staff.save(updated)
            self.ctx.log(actor, "staff.roles_changed", "staff", staff.id, roles=sorted(new_roles))
        return updated

    def reset_password(self, actor: Staff, staff_id: str, new_password: str) -> None:
        require(actor, Permission.STAFF_MANAGE)
        validate_password(new_password)
        with self.ctx.tx.transaction():
            staff = self._get(staff_id)
            self.ctx.staff.set_password(staff.id, self.ctx.hasher.hash(new_password), must_change=True)
            self.ctx.sessions.remove_for_staff(staff.id)
            self.ctx.log(actor, "staff.password_reset", "staff", staff.id)

    def set_active(self, actor: Staff, staff_id: str, active: bool) -> Staff:
        require(actor, Permission.STAFF_MANAGE)
        with self.ctx.tx.transaction():
            staff = self._get(staff_id)
            if not active:
                if staff.id == actor.id:
                    raise ValidationFailed("You cannot deactivate your own account")
                if Role.ADMIN in staff.roles:
                    self._keep_an_admin(staff)
                self.ctx.sessions.remove_for_staff(staff.id)
            updated = Staff(staff.id, staff.full_name, staff.username, staff.roles, active, staff.must_change_password)
            self.ctx.staff.save(updated)
            self.ctx.log(actor, "staff.activated" if active else "staff.deactivated", "staff", staff.id)
        return updated

    # --------------------------------------------------- teaching assignments

    def assign(self, actor: Staff, staff_id: str, class_section_id: str, subject_id: str) -> TeachingAssignment:
        require(actor, Permission.STAFF_MANAGE)
        ctx = self.ctx
        with ctx.tx.transaction():
            staff = self._get(staff_id)
            if not staff.active:
                raise ValidationFailed("This account is deactivated")
            section = ctx.classes.get(class_section_id)
            if section is None or section.is_group:
                raise NotFound("Class not found")
            if ctx.subjects.get(subject_id) is None:
                raise NotFound("Subject not found")
            if ctx.teaching.exists(staff_id, class_section_id, subject_id):
                raise Conflict("This teacher already teaches this subject to this class")
            assignment = TeachingAssignment(ctx.ids.new_id(), staff_id, class_section_id, subject_id)
            ctx.teaching.add(assignment)
            ctx.log(actor, "teaching.assigned", "teaching_assignment", assignment.id,
                    staff_id=staff_id, class_section_id=class_section_id, subject_id=subject_id)
        return assignment

    def unassign(self, actor: Staff, assignment_id: str) -> None:
        require(actor, Permission.STAFF_MANAGE)
        with self.ctx.tx.transaction():
            if not self.ctx.teaching.remove(assignment_id):
                raise NotFound("Teaching assignment not found")
            self.ctx.log(actor, "teaching.unassigned", "teaching_assignment", assignment_id)

    def assignments(self, actor: Staff, *, staff_id: str | None = None, class_section_id: str | None = None) -> list[TeachingAssignment]:
        # Everyone may see their own teaching load; only managers see everybody's.
        if staff_id != actor.id:
            require(actor, Permission.STAFF_MANAGE)
        return self.ctx.teaching.list(staff_id=staff_id, class_section_id=class_section_id)

    # --------------------------------------------------------------- helpers

    def _get(self, staff_id: str) -> Staff:
        staff = self.ctx.staff.get(staff_id)
        if staff is None:
            raise NotFound("Staff member not found")
        return staff

    def _keep_an_admin(self, staff: Staff) -> None:
        if staff.active and self.ctx.staff.count_active_with_role(Role.ADMIN) <= 1:
            raise ValidationFailed("The school must keep at least one active admin")


def _roles(roles: Iterable[str]) -> frozenset[Role]:
    try:
        parsed = frozenset(Role(r) for r in roles)
    except ValueError:
        raise ValidationFailed(f"Roles must be among: {', '.join(r.value for r in Role)}") from None
    if not parsed:
        raise ValidationFailed("Give the staff member at least one role")
    return parsed
