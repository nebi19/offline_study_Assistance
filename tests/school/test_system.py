"""Backups and restore, health, retention, deleting data, exports, QR codes."""

import sqlite3
import time

import pytest

from studyassistant.application.school.setup import FirstAdmin, SchoolProfile
from studyassistant.application.school.students import RosterRow
from studyassistant.application.school.system import DAY, Probes
from studyassistant.application.school.academic import ec_date
from studyassistant.container import build_school_services
from studyassistant.db import Database
from studyassistant.domain.errors import Conflict, NotFound, PermissionDenied, ValidationFailed
from studyassistant.domain.school.entities import SchoolType
from studyassistant.domain.school.insights import Period
from studyassistant.infrastructure.backups import BackupStore
from studyassistant.infrastructure.curriculum_catalog import StaticCatalog
from studyassistant.infrastructure.db.engine import SQLiteEngine
from studyassistant.infrastructure.qr import qr_matrix

from .conftest import FakeClock, PlainHasher
from .test_learning import INTEGERS, SETS


def open_school(folder, name="assistant.db", **parts):
    engine = SQLiteEngine(folder / name)
    svc = build_school_services(engine, StaticCatalog([SETS, INTEGERS]), hasher=PlainHasher(), **parts)
    return engine, svc


@pytest.fixture
def lab(tmp_path):
    clock = FakeClock(time.time())
    engine, svc = open_school(tmp_path, clock=clock)
    _, admin = svc.setup.run(SchoolProfile("Bole Primary School", SchoolType.GOVERNMENT), FirstAdmin("Almaz Tesfaye", "almaz", "director-pass"))
    year = svc.academic.create_year(admin, 2019, ec_date("2019-01-01"), ec_date("2019-10-30"))
    a = svc.academic.create_class(admin, year.id, "7", "A")
    svc.students.import_roster(admin, [RosterRow(2, "1", "Abebe", "M"), RosterRow(3, "2", "Sara", "F")], class_id=a.id, commit=True)
    coordinator = svc.staff.create(admin, "Yared Tadesse", "yared", "temporary1", ["lab_coordinator"])
    return {"engine": engine, "svc": svc, "admin": admin, "a": a, "clock": clock, "coordinator": coordinator, "folder": tmp_path}


def names(lab):
    return [e.student.full_name for e in lab["svc"].students.class_list(lab["admin"], lab["a"].id)[1]]


def test_restore_brings_back_data_and_can_be_undone(lab):
    svc, admin = lab["svc"], lab["admin"]
    token, _ = svc.auth.login("almaz", "director-pass")
    backup = svc.system.backup_now(lab["coordinator"])
    sara = svc.students.class_list(admin, lab["a"].id)[1][1].student
    svc.system.delete_student(admin, sara.id)
    assert names(lab) == ["Abebe"]

    assert svc.system.restore(lab["coordinator"], backup.name) == "Bole Primary School"
    assert names(lab) == ["Abebe", "Sara"]
    with pytest.raises(Exception, match="sign in"):
        svc.auth.authenticate(token)  # everyone signs in again
    undo = next(b for b in svc.system.backups(admin)[0] if b.kind == "before-restore")
    svc.system.restore(admin, undo.name)
    assert names(lab) == ["Abebe"]
    Database(lab["engine"]).set_unit_hidden("x", True)  # still writable


def test_restore_refuses_wrong_files(lab, tmp_path):
    svc, admin, store = lab["svc"], lab["admin"], lab["svc"].system.ctx.backups
    good = store.path(svc.system.backup_now(admin).name)
    junk = tmp_path / "junk.db"
    junk.write_bytes(b"hello")
    other = tmp_path / "other.db"
    sqlite3.connect(other).execute("CREATE TABLE t (x)").connection.commit()
    cut = tmp_path / "cut.db"
    cut.write_bytes(good.read_bytes()[:20000])
    newer = tmp_path / "newer.db"
    newer.write_bytes(good.read_bytes())
    with sqlite3.connect(newer) as conn:
        conn.execute("INSERT INTO schema_migrations VALUES (999, 'future', 0)")
    for path in (junk, other, cut, newer):
        with pytest.raises(ValidationFailed):
            svc.system.restore_file(admin, path)
    with pytest.raises(NotFound):
        svc.system.restore(admin, "../assistant.db")
    with pytest.raises(PermissionDenied):  # it would bring its own admin accounts
        svc.system.restore_file(lab["coordinator"], good)
    assert names(lab) == ["Abebe", "Sara"]


def test_a_broken_computer_is_replaced(lab, tmp_path):
    svc = lab["svc"]
    good = svc.system.ctx.backups.path(svc.system.backup_now(lab["admin"]).name)
    (tmp_path / "new").mkdir()
    _, fresh = open_school(tmp_path / "new")
    assert fresh.system.restore_on_new_computer(good) == "Bole Primary School"
    assert fresh.auth.login("almaz", "director-pass")
    with pytest.raises(Conflict):
        fresh.system.restore_on_new_computer(good)


def test_daily_backup_runs_once_a_day_and_keeps_two_weeks(lab, monkeypatch):
    svc, clock, store = lab["svc"], lab["clock"], lab["svc"].system.ctx.backups
    assert svc.system.daily() == ["backup"]
    assert svc.system.daily() == []
    clock.t += DAY
    folder = store.folder
    for n in range(20):  # older ones, as if from earlier days
        (folder / f"school-202001{n + 1:02d}-080000-daily.db").write_bytes(b"x")
        __import__("os").utime(folder / f"school-202001{n + 1:02d}-080000-daily.db", (n, n))
    monkeypatch.setattr(time, "strftime", lambda f: "20300101-080000")
    assert "backup" in svc.system.daily()
    assert len(store.list()) == 14


def test_copy_to_usb(lab, tmp_path):
    svc, admin = lab["svc"], lab["admin"]
    usb = tmp_path / "media" / "MY USB"
    usb.mkdir(parents=True)
    mounts = tmp_path / "mounts"
    mounts.write_text(f"/dev/sda1 / ext4 rw 0 0\n/dev/sdb1 {str(usb).replace(' ', chr(92) + '040')} vfat rw 0 0\n")
    object.__setattr__(svc.system.ctx, "backups", BackupStore(lab["engine"], tmp_path / "backups", mounts, (str(tmp_path / "media"),)))
    made = svc.system.backup_now(admin)
    _, [drive], copied = svc.system.backups(admin)
    assert drive.name == "MY USB" and copied is None
    saved = svc.system.copy_to_usb(admin, made.name, drive.path)
    assert saved.startswith(str(usb)) and svc.system.backups(admin)[2] is not None
    with pytest.raises(NotFound):
        svc.system.copy_to_usb(admin, made.name, "/etc")


def test_health_in_plain_language(lab):
    svc, who = lab["svc"], lab["coordinator"]
    bad = {i.name: i for i in svc.system.health(who, Probes(free_disk=lambda: 100, model=lambda: None))}
    assert {n for n, i in bad.items() if i.state == "bad"} == {"Textbooks", "AI model", "Disk space", "Daily backup"}
    assert all(i.action for i in bad.values() if i.state != "ok")
    svc.system.daily()
    good = svc.system.health(who, Probes(model=lambda: {"running": True, "chat_model": "q", "chat_model_installed": True}, units=lambda: 17))
    assert [i.name for i in good if i.state != "ok"] == ["Copy on USB"]


def test_retention_forgets_names_not_results(lab):
    svc, admin, engine = lab["svc"], lab["admin"], lab["engine"]
    sara = svc.students.class_list(admin, lab["a"].id)[1][1].student
    db = Database(engine)
    for _ in range(2):
        db.log_question("g7:u1", "What is a set?", "en", True, lab["a"].id, sara.id)
    engine.execute("UPDATE questions SET asked_at = ? WHERE id = 1", (Period(ec_date("2017-05-01")).bounds()[0],))
    assert svc.system.apply_retention() == 1  # 2019 is current and two years are kept: 2018 and 2019
    assert [r["student_id"] for r in engine.fetch_all("SELECT student_id FROM questions ORDER BY id")] == [None, sara.id]
    assert svc.system.apply_retention() == 0


def test_deleting_a_student_leaves_no_trace(lab):
    svc, admin, engine = lab["svc"], lab["admin"], lab["engine"]
    sara = svc.students.class_list(admin, lab["a"].id)[1][1].student
    db = Database(engine)
    db.save_quiz("q", "g7:u1", "en", [])
    db.log_question("g7:u1", "Sara asks", "en", True, lab["a"].id, sara.id)
    db.log_attempt("q", 1, 1, lab["a"].id, sara.id, answers=[(None, True)])
    db.log_exercise("g7:u1", True, lab["a"].id, sara.id)
    with pytest.raises(PermissionDenied):
        svc.system.delete_student(lab["coordinator"], sara.id)
    svc.students.withdraw(admin, sara.id)
    assert [s.full_name for s in svc.system.former_students(admin)] == ["Sara"]
    svc.system.delete_student(admin, sara.id)
    dump = "\n".join(line for line in engine._conn.iterdump() if "audit_log" not in line)
    assert sara.id not in dump and "Sara" not in dump


def test_anonymous_export_has_no_names_or_small_groups(lab):
    svc, admin = lab["svc"], lab["admin"]
    db = Database(lab["engine"])
    db.log_question("g7:u1", "Abebe wants to know", "en", False, lab["a"].id)
    db.log_exercise("g7:u1", True, lab["a"].id)
    sheet = svc.system.anonymous_usage(admin, Period())
    assert sheet.rows == [[2019, "7", 1, "Sets", 1, 2, 1, 1, 0, None, 1, None]]


@pytest.mark.parametrize("length", [5, 25, 60, 100, 150, 200])
def test_qr_codes_can_be_read(length):
    cv2, np = pytest.importorskip("cv2"), pytest.importorskip("numpy")
    text = ("http://192.168.1.10:8000/#card=" + "0123456789abcdef-" * 20)[:length]
    rows = np.array([[0 if x == "1" else 255 for x in r] for r in qr_matrix(text)], dtype=np.uint8)
    image = cv2.resize(np.pad(rows, 4, constant_values=255), None, fx=6, fy=6, interpolation=cv2.INTER_NEAREST)
    # The default QRCodeDetector misses some valid codes, even ones from OpenCV's own encoder.
    assert cv2.QRCodeDetectorAruco().detectAndDecode(image)[0] == text
