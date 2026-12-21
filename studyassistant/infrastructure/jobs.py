"""A tiny background job runner: one worker thread, jobs run one at a time.

The AI model can only do one thing at a time on a school computer, so a
single worker is the right size. Jobs are kept in memory; a restart forgets
them (the work they finished is already saved).
"""

from __future__ import annotations

import logging
import queue
import threading
import time
import uuid
from collections.abc import Callable
from dataclasses import replace

from ..application.ports import Job
from ..domain.errors import DomainError

log = logging.getLogger(__name__)
KEEP = 50


class ThreadJobQueue:
    def __init__(self, clock: Callable[[], float] = time.time) -> None:
        self._clock = clock
        self._jobs: dict[str, Job] = {}
        self._lock = threading.Lock()
        self._queue: queue.Queue[tuple[str, Callable[[], str]]] = queue.Queue()
        self._worker: threading.Thread | None = None

    def submit(self, kind: str, target: str, work: Callable[[], str]) -> Job:
        job = Job(uuid.uuid4().hex[:12], kind, target, "queued", "", self._clock())
        with self._lock:
            self._jobs[job.id] = job
            for old in sorted(self._jobs.values(), key=lambda j: j.created_at)[:-KEEP]:
                if old.state in ("done", "failed"):
                    del self._jobs[old.id]
            if self._worker is None or not self._worker.is_alive():
                self._worker = threading.Thread(target=self._run, name="jobs", daemon=True)
                self._worker.start()
        self._queue.put((job.id, work))
        return job

    def jobs(self) -> list[Job]:
        with self._lock:
            return sorted(self._jobs.values(), key=lambda j: j.created_at, reverse=True)

    def wait(self, timeout: float = 10) -> None:
        """Block until every queued job has finished (for tests and shutdown)."""
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if all(j.state in ("done", "failed") for j in self.jobs()):
                return
            time.sleep(0.01)
        raise TimeoutError("jobs still running")

    def _set(self, job_id: str, **changes: object) -> None:
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id] = replace(self._jobs[job_id], **changes)

    def _run(self) -> None:
        while True:
            job_id, work = self._queue.get()
            self._set(job_id, state="running")
            try:
                self._set(job_id, state="done", message=work() or "")
            except DomainError as exc:
                self._set(job_id, state="failed", message=exc.message)
            except Exception as exc:  # noqa: BLE001 - a failed job must not stop the worker
                log.exception("background job failed")
                self._set(job_id, state="failed", message=str(exc) or type(exc).__name__)
            finally:
                self._queue.task_done()


class InlineJobQueue(ThreadJobQueue):
    """Runs each job at once in the caller's thread (tests)."""

    def submit(self, kind: str, target: str, work: Callable[[], str]) -> Job:
        job = Job(uuid.uuid4().hex[:12], kind, target, "running", "", self._clock())
        with self._lock:
            self._jobs[job.id] = job
        try:
            self._set(job.id, state="done", message=work() or "")
        except DomainError as exc:
            self._set(job.id, state="failed", message=exc.message)
        return self._jobs[job.id]


def start_daily_work(work: Callable[[], object], every: float = 15 * 60) -> threading.Thread:
    """Call ``work`` now and then again regularly; it decides itself whether anything is due.

    Checking often, instead of at a fixed hour, suits computers that are switched off at night.
    """

    def run() -> None:
        while True:
            try:
                work()
            except Exception:  # noqa: BLE001 - try again next time; the health page shows an old backup
                log.exception("daily work failed")
            time.sleep(every)

    thread = threading.Thread(target=run, name="daily", daemon=True)
    thread.start()
    return thread
