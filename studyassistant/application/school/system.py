"""Keeping the system running: backups, restore, health, retention, deleting data."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from ...domain.calendar import new_year
from ...domain.errors import Conflict, NotFound, PermissionDenied, ValidationFailed
from ...domain.school.entities import Staff
from ...domain.school.insights import Period
from ...domain.school.roles import Permission
from ...domain.school.students import EnrolledStudent, Student
from ..ports import BackupFile, UsbDrive
from ..tables import Sheet
from .context import SchoolContext, require

DAY = 86400
BACKUP_EVERY = 20 * 3600        # a little under a day, so it runs every school day
USB_REMINDER = 7 * DAY
LOW_DISK = 5 * 1024**3
VERY_LOW_DISK = 1024**3
SMALL_GROUP = 5                 # results of fewer answers are not exported


@dataclass(frozen=True)
class HealthItem:
    name: str
    state: str      # ok | warn | bad
    message: str
    action: str = ""


@dataclass(frozen=True)
class Probes:
    """Facts about this computer, supplied by the outer layer."""

    free_disk: Callable[[], int] = lambda: 10**12
    model: Callable[[], dict | None] = lambda: None
    units: Callable[[], int] = lambda: 0


class SystemService:
    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    # --------------------------------------------------------------- backups

    def backups(self, actor: Staff) -> tuple[list[BackupFile], list[UsbDrive], float | None]:
        require(actor, Permission.SYSTEM_MANAGE)
        copied = self.ctx.state.get("last_usb_copy")
        return self.ctx.backups.list(), self.ctx.backups.drives(), float(copied) if copied else None

    def backup_now(self, actor: Staff) -> BackupFile:
        require(actor, Permission.SYSTEM_MANAGE)
        made = self.ctx.backups.create("manual")
        self.ctx.log(actor, "backup.created", "backup", made.name)
        return made

    def backup_path(self, actor: Staff, name: str) -> Path:
        """For downloading: it holds all the school's data, so it is logged."""
        require(actor, Permission.SYSTEM_MANAGE)
        path = self.ctx.backups.path(name)
        self.ctx.log(actor, "backup.downloaded", "backup", name)
        return path

    def copy_to_usb(self, actor: Staff, name: str, drive: str) -> str:
        require(actor, Permission.SYSTEM_MANAGE)
        saved = self.ctx.backups.copy_to(name, drive)
        self.ctx.state.set("last_usb_copy", str(self.ctx.clock.now()), self.ctx.clock.now())
        self.ctx.log(actor, "backup.copied_to_usb", "backup", name)
        return saved

    def restore(self, actor: Staff, name: str) -> str:
        """Go back to a backup kept on this computer."""
        require(actor, Permission.SYSTEM_MANAGE)
        return self._restore(self.ctx.backups.path(name), actor)

    def restore_file(self, actor: Staff, path: Path) -> str:
        """Restore a file from outside. It also brings its own staff accounts, so only a director may."""
        require(actor, Permission.SYSTEM_MANAGE)
        if not actor.can(Permission.SCHOOL_MANAGE):
            raise PermissionDenied("Only an administrator can restore a file from outside this computer")
        return self._restore(path, actor)

    def restore_on_new_computer(self, path: Path) -> str:
        """Before setup there is nobody to sign in; the caller checks this is the lab computer."""
        if self.ctx.schools.get() is not None:
            raise Conflict("This school is already set up. Sign in to restore a backup.")
        return self._restore(path, None)

    def _restore(self, path: Path, actor: Staff | None) -> str:
        school = self.ctx.backups.check(path)
        if not school:
            raise ValidationFailed("This backup has no school in it")
        if actor:
            self.ctx.backups.create("before-restore", keep=path.name)  # so a wrong restore can be undone
        self.ctx.backups.restore(path)
        with self.ctx.tx.transaction():
            self.ctx.privacy.end_all_sessions()
            who = actor.id if actor and self.ctx.staff.get(actor.id) else None
            self.ctx.audit.record(who, "backup.restored", "backup", "", {"file": path.name}, at=self.ctx.clock.now())
        return school

    def daily(self) -> list[str]:
        """Run often by the app; does the daily backup and clears expired data when due."""
        done, now = [], self.ctx.clock.now()
        latest = next((b for b in self.ctx.backups.list() if b.kind == "daily"), None)
        if latest is None or now - latest.created_at > BACKUP_EVERY or latest.created_at > now + DAY:
            self.ctx.backups.create("daily")
            done.append("backup")
        if now - float(self.ctx.state.get("last_retention") or 0) > DAY:
            if self.apply_retention():
                done.append("retention")
            self.ctx.state.set("last_retention", str(now), now)
        return done

    # ---------------------------------------------------------------- health

    def health(self, actor: Staff, probes: Probes) -> list[HealthItem]:
        """Plain-language status for the lab coordinator."""
        require(actor, Permission.SYSTEM_MANAGE)
        now = self.ctx.clock.now()
        items = [HealthItem("Study app", "ok", "Running")]
        units = probes.units()
        items.append(HealthItem("Textbooks", "ok", f"{units} units ready") if units else
                     HealthItem("Textbooks", "bad", "No textbook units are loaded", "Run scripts/setup.sh on this computer."))
        model = probes.model() or {}
        missing = [str(model.get(k)) for k in ("chat_model", "embed_model") if not model.get(f"{k}_installed", True)]
        if model.get("running") and not missing:
            items.append(HealthItem("AI model", "ok", "Running"))
        elif model.get("running"):
            items.append(HealthItem("AI model", "bad", f"Not installed: {', '.join(missing)}", "Run scripts/setup.sh on this computer."))
        else:
            items.append(HealthItem("AI model", "bad", "Not running. Lessons and approved quizzes still work; asking questions does not.",
                                    "Restart the computer. If this stays red, call support."))
        free = probes.free_disk()
        space = f"{free / 1024**3:.0f} GB free"
        items.append(HealthItem("Disk space", "ok", space) if free > LOW_DISK else HealthItem(
            "Disk space", "warn" if free > VERY_LOW_DISK else "bad", f"Only {space}", "Delete files you do not need, such as old videos."))
        latest = next(iter(self.ctx.backups.list()), None)
        if latest and now - latest.created_at < 3 * DAY:
            items.append(HealthItem("Daily backup", "ok", f"Last one {_ago(now - latest.created_at)}"))
        else:
            items.append(HealthItem("Daily backup", "bad", f"Last one {_ago(now - latest.created_at)}" if latest else "No backup yet",
                                    "Press “Back up now” below."))
        copied = float(self.ctx.state.get("last_usb_copy") or 0)
        items.append(HealthItem("Copy on USB", "ok", f"Last copied {_ago(now - copied)}") if now - copied < USB_REMINDER else HealthItem(
            "Copy on USB", "warn", f"Last copied {_ago(now - copied)}" if copied else "Never copied",
            "Once a week, copy a backup to a USB stick. If this computer breaks, that copy saves the school's data."))
        return items

    # --------------------------------------------------- privacy and deletion

    def apply_retention(self) -> int:
        """Remove names from learning activity older than the school's setting. Marks and counts stay."""
        school = self.ctx.schools.get()
        year = next((y for y in self.ctx.years.list() if y.is_current), None)
        if school is None or year is None:
            return 0
        low, _ = Period(new_year(year.ec_year - school.retention_years + 1)).bounds()
        with self.ctx.tx.transaction():
            count = self.ctx.privacy.forget_activity_before(low)
            if count:
                self.ctx.log(None, "retention.applied", "school", school.id, records=count, years=school.retention_years)
        return count

    def former_students(self, actor: Staff) -> list[Student]:
        """Students with no class this year (left the school), whose data is still kept."""
        require(actor, Permission.SCHOOL_MANAGE)
        year = next((y for y in self.ctx.years.list() if y.is_current), None)
        return self.ctx.privacy.without_class(year.id) if year else []

    def delete_student(self, actor: Staff, student_id: str) -> None:
        """Erase a student completely: record, activity and marks. Cannot be undone."""
        require(actor, Permission.SCHOOL_MANAGE)
        with self.ctx.tx.transaction():
            if self.ctx.students.get(student_id) is None:
                raise NotFound("Student not found")
            self.ctx.privacy.delete_student(student_id)
            self.ctx.log(actor, "student.deleted", "student", student_id)

    # --------------------------------------------------------------- exports

    def students_sheets(self, actor: Staff, sections: list[tuple[str, list[EnrolledStudent]]]) -> list[Sheet]:
        require(actor, Permission.DATA_EXPORT)
        self.ctx.log(actor, "export.students", "school", "", classes=[label for label, _ in sections])
        return [
            Sheet(label, ["No.", "Full name", "Sex", "Class", "Guardian", "Phone"], [
                [e.enrollment.roster_no, e.student.full_name, e.student.sex.value, label, e.student.guardian_name, e.student.guardian_phone]
                for e in students])
            for label, students in sections
        ]

    def anonymous_usage(self, actor: Staff, period: Period) -> Sheet:
        """Counts per grade and unit for funders or the education office: no names, classes or question text."""
        require(actor, Permission.DATA_EXPORT)
        require(actor, Permission.OVERVIEW_VIEW)
        year = next((y for y in self.ctx.years.list() if y.is_current), None)
        classes = self.ctx.classes.list(year.id) if year else []
        rows: list[list[object]] = []
        for unit in sorted(self.ctx.catalog.units(), key=lambda u: (u.grade, u.number, u.id)):
            for_grade = [c for c in classes if c.grade == unit.grade]
            t = self.ctx.activity.unit_tallies(*period.bounds(), [c.id for c in classes]).get(unit.id)
            if t is None:
                continue
            rows.append([
                year.ec_year if year else None, unit.grade, unit.number, unit.title, len(for_grade),
                sum(self.ctx.students.count_in_class(c.id) for c in for_grade), t.questions, t.unanswered,
                t.quiz_answers, t.quiz_percent if t.quiz_answers >= SMALL_GROUP else None,
                t.exercises, t.exercise_percent if t.exercises >= SMALL_GROUP else None])
        self.ctx.log(actor, "export.anonymous_usage", "school")
        return Sheet("Usage", ["Year (E.C.)", "Grade", "Unit", "Unit title", "Classes", "Students in grade", "Questions asked",
                               "Not in the textbook", "Quiz answers", "Quiz % right", "Exercises checked", "Exercises % right"], rows)


def _ago(seconds: float) -> str:
    if seconds < 3600:
        return "less than an hour ago"
    hours = int(seconds // 3600)
    if hours < 24:
        return f"{hours} hour{'s' if hours > 1 else ''} ago"
    days = hours // 24
    return f"{days} day{'s' if days > 1 else ''} ago"
