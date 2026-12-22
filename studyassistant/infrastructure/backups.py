"""Backup files on the lab computer and on USB drives."""

from __future__ import annotations

import os
import re
import shutil
import sqlite3
import time
from contextlib import closing
from pathlib import Path

from ..application.ports import BackupFile, UsbDrive
from ..domain.errors import NotFound, ValidationFailed
from .db.engine import SQLiteEngine
from .db.migrations import migration_files

_NAME = re.compile(r"^school-(\d{8}-\d{6}(?:-\d+)?)-(daily|manual|before-restore|before-upgrade)\.db$")
KEEP = {"daily": 14, "manual": 10, "before-restore": 5, "before-upgrade": 5}
USB_ROOTS = ("/media/", "/run/media/")


class BackupStore:
    def __init__(self, db: SQLiteEngine, folder: Path, mounts: Path = Path("/proc/mounts"), usb_roots: tuple[str, ...] = USB_ROOTS) -> None:
        self.db = db
        self.folder = folder
        self._mounts = mounts
        self._usb_roots = usb_roots

    # ---------------------------------------------------------------- making

    def create(self, kind: str, keep: str = "") -> BackupFile:
        """``keep`` names an older backup that must not be cleaned up now (it is about to be restored)."""
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        path, n = self.folder / f"school-{stamp}-{kind}.db", 2
        while path.exists():  # two in the same second
            path, n = self.folder / f"school-{stamp}-{n}-{kind}.db", n + 1
        part = path.with_suffix(".part")
        part.unlink(missing_ok=True)
        try:
            self.db.backup_to(part)
            os.chmod(part, 0o600)  # names and marks
            self.check(part)
            _flush(part)
            part.replace(path)
        finally:
            part.unlink(missing_ok=True)
        self._prune(kind, keep)
        return self._file(path)

    def _prune(self, kind: str, keep: str) -> None:
        same = [b for b in self.list() if b.kind == kind and b.name != keep]
        for old in same[KEEP[kind]:]:
            (self.folder / old.name).unlink(missing_ok=True)

    # --------------------------------------------------------------- reading

    def list(self) -> list[BackupFile]:
        """Newest first."""
        found = [self._file(p) for p in self.folder.glob("school-*.db") if _NAME.match(p.name)] if self.folder.exists() else []
        return sorted(found, key=lambda b: (b.created_at, b.name), reverse=True)

    def _file(self, path: Path) -> BackupFile:
        info = path.stat()
        return BackupFile(path.name, _NAME.match(path.name)[2], info.st_mtime, info.st_size)  # type: ignore[index]

    def path(self, name: str) -> Path:
        path = self.folder / name
        if not _NAME.match(name) or not path.is_file():
            raise NotFound("Backup not found")
        return path

    def check(self, path: Path) -> str:
        """Refuse anything that is not a complete backup of this app. Returns the school's name."""
        problem = ValidationFailed("This file is not a backup of the study assistant, or it is damaged")
        try:
            with open(path, "rb") as f:
                if f.read(16) != b"SQLite format 3\x00":
                    raise problem
            with closing(sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)) as conn:
                if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise problem
                versions = {v for (v,) in conn.execute("SELECT version FROM schema_migrations")}
                if conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'trigger' LIMIT 1").fetchone():
                    raise problem  # this app has none
                names = conn.execute("SELECT name_en FROM school LIMIT 1").fetchone() if 2 in versions else None
        except (sqlite3.Error, OSError) as exc:
            raise problem from exc
        if not versions:
            raise problem
        if max(versions) > migration_files()[-1][0]:
            raise ValidationFailed("This backup comes from a newer version of the app. Update the app first.")
        return names[0] if names else ""

    def restore(self, path: Path) -> None:
        self.db.restore_from(path)

    # ------------------------------------------------------------------- USB

    def drives(self) -> list[UsbDrive]:
        """Removable drives mounted on this computer that can be written to."""
        try:
            lines = self._mounts.read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
        found = []
        for line in lines:
            fields = line.split(" ")
            if len(fields) < 2:
                continue
            point = re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), fields[1])
            if point.startswith(self._usb_roots) and os.access(point, os.W_OK):
                found.append(UsbDrive(point, Path(point).name, shutil.disk_usage(point).free))
        return found

    def copy_to(self, name: str, drive: str) -> str:
        source = self.path(name)
        target = next((d for d in self.drives() if d.path == drive), None)
        if target is None:
            raise NotFound("That USB drive is no longer connected")
        if target.free < source.stat().st_size + 1_000_000:
            raise ValidationFailed("The USB drive is full")
        folder = Path(target.path) / "study-assistant-backups"
        part = folder / (name + ".part")
        try:
            folder.mkdir(exist_ok=True)
            shutil.copyfile(source, part)
            _flush(part)
            self.check(part)  # read back what is on the drive
            part.replace(folder / name)
        except OSError as exc:
            raise ValidationFailed("Copying failed. Check the USB drive and try again.") from exc
        return str(folder / name)


def _flush(path: Path) -> None:
    with open(path, "rb+") as f:
        os.fsync(f.fileno())
