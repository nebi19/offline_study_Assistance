"""Staff sign-in: password check with lock-out, and bearer-token sessions.

There is no e-mail or SMS recovery (no internet): an admin resets passwords.
"""

from __future__ import annotations

from ...domain.errors import AuthenticationFailed, ValidationFailed
from ...domain.school.entities import Staff, validate_password
from .context import SchoolContext

MAX_FAILED_LOGINS = 5
LOCKOUT_SECONDS = 5 * 60
SESSION_SECONDS = 12 * 60 * 60  # one school day; staff sign in again tomorrow


class AuthService:
    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    def login(self, username: str, password: str) -> tuple[str, Staff]:
        """Returns a bearer token and the staff member. Same error for every failure."""
        ctx = self.ctx
        now = ctx.clock.now()
        refused = AuthenticationFailed("Wrong username or password")
        creds = ctx.staff.credentials((username or "").strip().lower())
        if creds is None or not creds.staff.active:
            ctx.hasher.verify(password, "")  # spend the same time as a real check
            raise refused
        if creds.locked_until and creds.locked_until > now:
            raise AuthenticationFailed("Too many wrong passwords. Try again in a few minutes.")
        if not ctx.hasher.verify(password, creds.password_hash):
            # Committed before raising: a rolled-back failure would never lock anyone out.
            failures = creds.failed_logins + 1
            locked = now + LOCKOUT_SECONDS if failures >= MAX_FAILED_LOGINS else None
            with ctx.tx.transaction():
                ctx.staff.record_login(creds.staff.id, success=False, at=now, locked_until=locked)
                if locked:
                    ctx.log(creds.staff, "auth.locked_out", "staff", creds.staff.id)
            raise refused
        with ctx.tx.transaction():
            ctx.staff.record_login(creds.staff.id, success=True, at=now, locked_until=None)
            token = ctx.tokens.new_token()
            ctx.sessions.add(ctx.tokens.digest(token), creds.staff.id, now, now + SESSION_SECONDS)
            ctx.log(creds.staff, "auth.login", "staff", creds.staff.id)
        return token, creds.staff

    def authenticate(self, token: str) -> Staff:
        """The signed-in staff member for a bearer token, or AuthenticationFailed."""
        if not token:
            raise AuthenticationFailed("Please sign in")
        staff_id = self.ctx.sessions.staff_id_for(self.ctx.tokens.digest(token), self.ctx.clock.now())
        staff = self.ctx.staff.get(staff_id) if staff_id else None
        if staff is None or not staff.active:
            raise AuthenticationFailed("Your session has ended. Please sign in again.")
        return staff

    def logout(self, token: str) -> None:
        self.ctx.sessions.remove(self.ctx.tokens.digest(token))

    def change_password(self, actor: Staff, current: str, new: str) -> None:
        ctx = self.ctx
        validate_password(new)
        if current == new:
            raise ValidationFailed("Choose a password different from the current one")
        with ctx.tx.transaction():
            creds = ctx.staff.credentials(actor.username)
            if creds is None or not ctx.hasher.verify(current, creds.password_hash):
                raise AuthenticationFailed("The current password is wrong")
            ctx.staff.set_password(actor.id, ctx.hasher.hash(new), must_change=False)
            ctx.log(actor, "auth.password_changed", "staff", actor.id)
