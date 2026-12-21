"""FastAPI dependencies: services, the signed-in staff member, permission checks."""

from __future__ import annotations

import hmac
import os
from collections.abc import Callable

from fastapi import Depends, Header, Request

from ..application.school.students import Learner
from ..container import SchoolServices
from ..domain.errors import AuthenticationFailed, PermissionDenied
from ..domain.school.entities import Staff
from ..domain.school.roles import Permission

_LOOPBACK = {"127.0.0.1", "::1", "localhost"}


def services(request: Request) -> SchoolServices:
    return request.app.state.school


def bearer_token(authorization: str = Header(default="")) -> str:
    scheme, _, token = authorization.partition(" ")
    return token.strip() if scheme.lower() == "bearer" else ""


def current_staff(token: str = Depends(bearer_token), s: SchoolServices = Depends(services)) -> Staff:
    return s.auth.authenticate(token)


def optional_staff(token: str = Depends(bearer_token), s: SchoolServices = Depends(services)) -> Staff | None:
    if not token:
        return None
    try:
        return s.auth.authenticate(token)
    except AuthenticationFailed:
        return None


def requires(permission: Permission) -> Callable[..., Staff]:
    """Route guard: ``staff: Staff = Depends(requires(Permission.X))``.

    The use cases check permissions again; this guard makes the rule visible
    on the route and refuses early.
    """

    def guard(staff: Staff = Depends(current_staff)) -> Staff:
        if not staff.can(permission):
            raise PermissionDenied("You do not have permission to do this", permission=str(permission))
        return staff

    return guard


def legacy_pin_ok(pin: str) -> bool:
    """The shared TEACHER_PIN from before staff accounts (empty = no PIN set)."""
    expected = os.getenv("TEACHER_PIN", "")
    return not expected or hmac.compare_digest(pin.encode(), expected.encode())


def setup_allowed(request: Request, x_teacher_pin: str = Header(default="")) -> None:
    """First-run setup creates the first admin, so not just anyone on the network may run it.

    Allowed from the lab PC itself, or from another device with the TEACHER_PIN
    (when one is set).
    """
    host = request.client.host if request.client else ""
    pin_set = bool(os.getenv("TEACHER_PIN", ""))
    if host in _LOOPBACK or (pin_set and legacy_pin_ok(x_teacher_pin)):
        return
    raise PermissionDenied(
        "Run the first-time setup on the lab computer itself"
        + (" or give the teacher PIN" if pin_set else "")
    )


def current_learner(
    x_student_token: str = Header(default=""),
    x_class_id: str = Header(default=""),
    s: SchoolServices = Depends(services),
) -> Learner | None:
    """Who uses the student page: a signed-in student, a chosen class, or nobody (None).

    An expired student token is refused (401) so the page can ask the student
    to sign in again, rather than quietly recording work against no one.
    """
    if not s.setup.is_configured():
        return None
    return s.student_auth.learner(x_student_token.strip(), x_class_id.strip())
