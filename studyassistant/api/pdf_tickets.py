"""Who opens a textbook PDF.

The browser's own viewer loads the PDF (in an <iframe> or a new tab), so the
request cannot carry the student page's X-Student-Token header, and the token
itself must not appear in an address. The library gives each student's page an
address with a ticket instead. A ticket only says who is asking: whether an
exam closes the book is decided when the PDF is requested, so an address
copied before the exam does not open the book during it.

Tickets are kept in memory. One that is unknown (the server was restarted) or
whose student signed out counts as "somebody without a class", who can read
the book except while an exam runs.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from collections import OrderedDict
from threading import Lock

from ..application.school.students import Learner, StudentAuthService
from ..domain.errors import DomainError

KEPT = 5000          # more than the sign-ins of a school day; the oldest go first


class PdfTickets:
    def __init__(self) -> None:
        self._key = secrets.token_bytes(32)
        self._holders: OrderedDict[str, tuple[str, str]] = OrderedDict()
        self._lock = Lock()

    def issue(self, token: str, class_id: str) -> str:
        """The ticket of a signed-in student or a chosen class; the same one each time. Empty for nobody."""
        if not (token or class_id):
            return ""
        ticket = hmac.new(self._key, f"{token}|{class_id}".encode(), hashlib.sha256).hexdigest()[:32]
        with self._lock:
            self._holders[ticket] = (token, class_id)
            self._holders.move_to_end(ticket)
            while len(self._holders) > KEPT:
                self._holders.popitem(last=False)
        return ticket

    def learner(self, ticket: str, auth: StudentAuthService) -> Learner | None:
        """Who holds this ticket now, or None."""
        with self._lock:
            holder = self._holders.get(ticket)
        if holder is None:
            return None
        try:
            return auth.learner(*holder)
        except DomainError:          # signed out, or the class is from last year
            return None
