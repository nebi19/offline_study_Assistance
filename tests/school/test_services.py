"""Use cases against a real (in-memory) SQLite database."""

from datetime import timedelta

import pytest

from studyassistant.application.school.academic import TermInput, ec_date
from studyassistant.application.school.auth import LOCKOUT_SECONDS, MAX_FAILED_LOGINS
from studyassistant.application.school.setup import FirstAdmin, SchoolProfile
from studyassistant.domain.errors import AuthenticationFailed, Conflict, PermissionDenied, ValidationFailed
from studyassistant.domain.school.entities import SchoolType, StudentMode
from studyassistant.domain.school.roles import Role


def test_setup_runs_once_and_creates_an_admin(svc, admin):
    assert svc.setup.is_configured()
    assert admin.roles == {Role.ADMIN}
    with pytest.raises(Conflict):
        svc.setup.run(SchoolProfile("Other", SchoolType.PRIVATE), FirstAdmin("X Y", "xy1", "password1"))
    assert [e.action for e in svc.audit.recent(admin)] == ["school.setup"]


def test_login_logout_and_sessions(svc, admin, clock):
    token, staff = svc.auth.login("ALMAZ ", "director-pass")
    assert staff.id == admin.id
    assert svc.auth.authenticate(token).id == admin.id
    svc.auth.logout(token)
    with pytest.raises(AuthenticationFailed):
        svc.auth.authenticate(token)
    token, _ = svc.auth.login("almaz", "director-pass")
    clock.t += 13 * 3600  # sessions last one school day
    with pytest.raises(AuthenticationFailed):
        svc.auth.authenticate(token)


def test_wrong_passwords_lock_the_account_for_a_while(svc, admin, clock):
    for _ in range(MAX_FAILED_LOGINS):
        with pytest.raises(AuthenticationFailed, match="Wrong username"):
            svc.auth.login("almaz", "wrong-password")
    with pytest.raises(AuthenticationFailed, match="Too many"):
        svc.auth.login("almaz", "director-pass")  # even the right password waits
    clock.t += LOCKOUT_SECONDS + 1
    assert svc.auth.login("almaz", "director-pass")[1].id == admin.id
    assert "auth.locked_out" in [e.action for e in svc.audit.recent(admin)]


def test_unknown_user_gets_the_same_answer(svc, admin):
    with pytest.raises(AuthenticationFailed, match="Wrong username or password"):
        svc.auth.login("nobody", "whatever1")


def test_academic_year_in_ethiopian_calendar_with_default_semesters(svc, admin):
    year = svc.academic.create_year(admin, 2019, ec_date("2019-01-01"), ec_date("2019-10-30"))
    assert year.is_current and year.label == "2019 E.C."
    assert [t.name for t in year.terms] == ["Semester 1", "Semester 2"]
    assert year.terms[0].ends_on + timedelta(days=1) == year.terms[1].starts_on
    with pytest.raises(Conflict):
        svc.academic.create_year(admin, 2019, ec_date("2019-01-01"), ec_date("2019-10-30"))

    custom = svc.academic.create_year(admin, 2020, ec_date("2020-01-05"), ec_date("2020-10-30"), [
        TermInput("Term 1", ec_date("2020-01-05"), ec_date("2020-04-30")),
        TermInput("Term 2", ec_date("2020-05-10"), ec_date("2020-10-30")),
    ])
    assert not custom.is_current  # the first year stays current until changed
    assert svc.academic.set_current_year(admin, custom.id).is_current
    assert [y.ec_year for y in svc.academic.years()] == [2020, 2019]
    assert svc.academic.current_year().id == custom.id


def test_classes_subjects_and_teaching(svc, admin):
    year = svc.academic.create_year(admin, 2019, ec_date("2019-01-01"), ec_date("2019-10-30"))
    maths = svc.academic.create_subject(admin, "math", "Mathematics", "ሒሳብ", ("g7-math", "g8-math"))
    with pytest.raises(Conflict):
        svc.academic.create_subject(admin, "MATH", "Maths again")
    teacher = svc.staff.create(admin, "Dawit Bekele", "dawit", "temporary1", ["teacher", "homeroom"])
    assert teacher.must_change_password
    b = svc.academic.create_class(admin, year.id, "8", "b", homeroom_staff_id=teacher.id)
    a = svc.academic.create_class(admin, year.id, "8", "A")
    svc.academic.create_class(admin, year.id, "7", "A")
    assert [c.label for c in svc.academic.classes(year.id)] == ["7A", "8A", "8B"]
    with pytest.raises(Conflict):
        svc.academic.create_class(admin, year.id, "8", "B")

    assignment = svc.staff.assign(admin, teacher.id, b.id, maths.id)
    svc.staff.assign(admin, teacher.id, a.id, maths.id)
    with pytest.raises(Conflict):
        svc.staff.assign(admin, teacher.id, b.id, maths.id)
    # a teacher may see their own teaching load, not everyone's
    assert len(svc.staff.assignments(teacher, staff_id=teacher.id)) == 2
    with pytest.raises(PermissionDenied):
        svc.staff.assignments(teacher)
    svc.staff.unassign(admin, assignment.id)
    assert len(svc.staff.assignments(admin, class_section_id=b.id)) == 0


def test_teachers_cannot_manage_the_school(svc, admin):
    teacher = svc.staff.create(admin, "Hana Girma", "hana", "temporary1", ["teacher"])
    with pytest.raises(PermissionDenied):
        svc.staff.create(teacher, "Someone", "someone", "temporary1", ["admin"])
    with pytest.raises(PermissionDenied):
        svc.academic.update_school(teacher, {"name_en": "Renamed"})
    with pytest.raises(PermissionDenied):
        svc.audit.recent(teacher)


def test_the_school_always_keeps_an_admin(svc, admin):
    with pytest.raises(ValidationFailed, match="at least one active admin"):
        svc.staff.set_roles(admin, admin.id, ["teacher"])
    with pytest.raises(ValidationFailed, match="your own account"):
        svc.staff.set_active(admin, admin.id, False)
    deputy = svc.staff.create(admin, "Meron Alemu", "meron", "temporary1", ["admin"])
    assert svc.staff.set_roles(admin, admin.id, ["teacher"]).roles == {Role.TEACHER}
    with pytest.raises(ValidationFailed):
        svc.staff.set_active(deputy, deputy.id, False)


def test_password_reset_ends_sessions_and_forces_a_change(svc, admin):
    teacher = svc.staff.create(admin, "Hana Girma", "hana", "temporary1", ["teacher"])
    token, _ = svc.auth.login("hana", "temporary1")
    svc.staff.reset_password(admin, teacher.id, "new-temp-2")
    with pytest.raises(AuthenticationFailed):
        svc.auth.authenticate(token)
    token, staff = svc.auth.login("hana", "new-temp-2")
    assert staff.must_change_password
    svc.auth.change_password(staff, "new-temp-2", "my-own-password")
    assert not svc.auth.login("hana", "my-own-password")[1].must_change_password


def test_deactivated_staff_cannot_sign_in(svc, admin):
    teacher = svc.staff.create(admin, "Hana Girma", "hana", "temporary1", ["teacher"])
    token, _ = svc.auth.login("hana", "temporary1")
    svc.staff.set_active(admin, teacher.id, False)
    with pytest.raises(AuthenticationFailed):
        svc.auth.authenticate(token)
    with pytest.raises(AuthenticationFailed):
        svc.auth.login("hana", "temporary1")


def test_school_settings(svc, admin):
    with pytest.raises(ValidationFailed, match="consent"):
        svc.academic.update_school(admin, {"student_mode": StudentMode.SIGNED_IN})
    school = svc.academic.update_school(
        admin, {"student_mode": StudentMode.SIGNED_IN, "retention_years": 3}, guardian_consent_confirmed=True
    )
    assert school.student_mode == StudentMode.SIGNED_IN and school.retention_years == 3
    assert svc.academic.school().name_en == "Bole Primary School"
    with pytest.raises(ValidationFailed):
        svc.academic.update_school(admin, {"password": "x"})
    assert "school.signed_in_mode_enabled" in [e.action for e in svc.audit.recent(admin)]


def test_failed_use_case_leaves_no_partial_data(svc, admin, engine):
    year = svc.academic.create_year(admin, 2019, ec_date("2019-01-01"), ec_date("2019-10-30"))
    before = engine.fetch_one("SELECT COUNT(*) FROM audit_log")[0]
    with pytest.raises(Conflict):
        svc.academic.create_year(admin, 2019, ec_date("2019-01-01"), ec_date("2019-10-30"))
    assert engine.fetch_one("SELECT COUNT(*) FROM audit_log")[0] == before
    assert engine.fetch_one("SELECT COUNT(*) FROM terms WHERE academic_year_id != ?", (year.id,))[0] == 0


def test_my_classes(svc, admin):
    year = svc.academic.create_year(admin, 2019, ec_date("2019-01-01"), ec_date("2019-10-30"))
    teacher = svc.staff.create(admin, "Hana Girma", "hana", "temporary1", ["teacher"])
    a = svc.academic.create_class(admin, year.id, "8", "A")
    svc.academic.create_class(admin, year.id, "8", "B")
    maths = svc.academic.create_subject(admin, "MATH", "Mathematics")
    svc.staff.assign(admin, teacher.id, a.id, maths.id)
    assert [c.label for c in svc.academic.my_classes(teacher, year.id)] == ["8A"]
    assert len(svc.academic.my_classes(admin, year.id)) == 2
    lab = svc.staff.create(admin, "Lab Assistant", "lab", "temporary1", ["lab_coordinator"])
    assert len(svc.academic.my_classes(lab, year.id)) == 2


def test_school_update_logs_only_what_changed(svc, admin):
    school = svc.academic.school()
    svc.academic.update_school(admin, {"name_en": school.name_en, "phone": "0116 123456"})
    entry = next(e for e in svc.audit.recent(admin) if e.action == "school.updated")
    assert entry.details["fields"] == ["phone"]
