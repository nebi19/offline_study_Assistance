"""FastAPI dependencies: services, the signed-in staff member, permission checks."""

from __future__ import annotations

import hmac
import os
from collections.abc import Callable

from fastapi import Depends, Header, Request

from ..application.school.students import Learner
from ..container import SchoolServices
from ..domain.errors import AuthenticationFailed, Conflict, PermissionDenied
from ..domain.school.entities import Staff
from ..domain.school.roles import Permission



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


def setup_allowed(request: Request, x_setup_code: str = Header(default=""), s: SchoolServices = Depends(services)) -> None:
    """First-run setup creates the first admin: only with the one-time setup code.

    The code is shown in the server's console and saved next to the database,
    so only whoever runs the server can use it. There is no other way in.
    """
    if s.setup.is_configured():
        raise PermissionDenied("This school is already set up")
    if not request.app.state.setup_code.check(x_setup_code):
        raise PermissionDenied("Wrong setup code. It is shown in the server window and in setup-code.txt next to the database.")


def setup_done(request: Request) -> None:
    """The setup code is used up once the school has its admin."""
    request.app.state.setup_code.discard()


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


def learner_outside_exam(
    learner: Learner | None = Depends(current_learner), s: SchoolServices = Depends(services)
) -> Learner | None:
    """For study routes (reading, asking, checking, quizzes): closed while an exam-mode contest runs.

    Refused with 409 and the contest's id and end, so the page can send the
    student to the contest instead.
    """
    if not s.setup.is_configured():
        return learner
    exam = s.contests.exam_for(learner)
    if exam is not None:
        raise Conflict("An exam is running. Only the contest is open until it ends.",
                       exam=exam.id, ends_at=exam.ends_at)
    return learner
