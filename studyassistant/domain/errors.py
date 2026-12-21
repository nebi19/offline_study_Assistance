"""Errors raised by the domain and application layers.

They describe *what* went wrong in business terms. The API layer decides how
each one is shown (HTTP status), so no inner layer knows about HTTP.
"""

from __future__ import annotations


class DomainError(Exception):
    """Base class. ``code`` is a stable, machine-readable name for clients."""

    code = "error"

    def __init__(self, message: str, **details: object) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


class ValidationFailed(DomainError):
    code = "validation_failed"


class NotFound(DomainError):
    code = "not_found"


class Conflict(DomainError):
    """The request clashes with existing data, e.g. a duplicate username."""

    code = "conflict"


class AuthenticationFailed(DomainError):
    code = "authentication_failed"


class PermissionDenied(DomainError):
    code = "permission_denied"
