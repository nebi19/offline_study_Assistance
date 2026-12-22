"""Students: roster import, class lists, transfers, sign-in cards and student sign-in."""

import pytest

from studyassistant.application.school.academic import ec_date
from studyassistant.application.school.students import LOCKOUT_SECONDS, MAX_FAILED_LOGINS, RosterRow
from studyassistant.domain.errors import AuthenticationFailed, Conflict, NotFound, PermissionDenied, ValidationFailed
from studyassistant.domain.school.students import normalise_phone, parse_sex
from studyassistant.infrastructure.importers.roster_csv import TEMPLATE, parse_roster_csv


@pytest.fixture
def school(svc, admin):
    """A current year with 8A (homeroom: Dawit) and 8B."""
    year = svc.academic.create_year(admin, 2019, ec_date("2019-01-01"), ec_date("2019-10-30"))
    dawit = svc.staff.create(admin, "Dawit Bekele", "dawit", "temporary1", ["teacher", "homeroom"])
    a = svc.academic.create_class(admin, year.id, "8", "A", homeroom_staff_id=dawit.id)
    b = svc.academic.create_class(admin, year.id, "8", "B")
    return {"year": year, "dawit": dawit, "8A": a, "8B": b}


def rows(*items):
    return [RosterRow(n + 2, *item) for n, item in enumerate(items)]


def signed_in_mode(svc, admin):
    svc.academic.update_school(admin, {"student_mode": "signed_in"}, guardian_consent_confirmed=True)


# ------------------------------------------------------------------ domain


def test_sex_and_phone_parsing():
    assert str(parse_sex("female")) == "F" and str(parse_sex("ወንድ")) == "M" and str(parse_sex("")) == ""
    with pytest.raises(ValidationFailed):
        parse_sex("x")
    assert normalise_phone("+251 911-234 567") == "0911234567"
    assert normalise_phone("") == ""


# ------------------------------------------------------------------ import


def test_preview_does_not_save_and_commit_does(svc, admin, school):
    data = rows(("1", "Abebe Kebede", "M", "8A"), ("2", "Sara Ali", "F", "8 a"), ("1", "Meron Haile", "F", "8B"))
    preview = svc.students.import_roster(admin, data)
    assert preview.ok and preview.created == 3 and not preview.committed
    assert svc.students.class_list(admin, school["8A"].id)[1] == []

    report = svc.students.import_roster(admin, data, commit=True)
    assert report.committed
    names = [e.student.full_name for e in svc.students.class_list(admin, school["8A"].id)[1]]
    assert names == ["Abebe Kebede", "Sara Ali"]


def test_reimport_updates_by_class_and_roster_number(svc, admin, school):
    svc.students.import_roster(admin, rows(("1", "Abebe Kebede", "M", "8A")), commit=True)
    again = svc.students.import_roster(admin, rows(("1", "Abebe Kebede Alemu", "M", "8A", "Kebede", "0911 234567")),
                                       commit=True)
    assert again.updated == 1 and again.created == 0
    [entry] = svc.students.class_list(admin, school["8A"].id)[1]
    assert entry.student.full_name == "Abebe Kebede Alemu" and entry.student.guardian_phone == "0911234567"


def test_one_bad_row_blocks_the_whole_import(svc, admin, school):
    report = svc.students.import_roster(admin, rows(
        ("1", "Abebe Kebede", "M", "8A"),
        ("1", "Sara Ali", "F", "8A"),        # same roster number twice
        ("x", "Meron Haile", "F", "8A"),     # not a number
        ("3", "", "F", "8A"),                # no name
        ("4", "Yonas", "M", "9Z"),           # unknown class
    ), commit=True)
    assert not report.ok and not report.committed
    errors = {r.line: r.errors for r in report.rows}
    assert errors[2] == []
    assert "used twice" in errors[3][0] and "line 2" in errors[3][0]
    assert "roster number" in errors[4][0]
    assert errors[5] and "Unknown class" in errors[6][0]
    assert svc.students.class_list(admin, school["8A"].id)[1] == []


def test_import_into_a_chosen_class_ignores_the_class_column(svc, admin, school):
    report = svc.students.import_roster(admin, rows(("1", "Abebe", "M", "")), class_id=school["8B"].id, commit=True)
    assert report.committed
    assert len(svc.students.class_list(admin, school["8B"].id)[1]) == 1


def test_homeroom_teachers_manage_only_their_class(svc, admin, school):
    dawit = school["dawit"]
    ok = svc.students.import_roster(dawit, rows(("1", "Abebe", "M", "8A")), commit=True)
    assert ok.committed
    refused = svc.students.import_roster(dawit, rows(("1", "Sara", "F", "8B")))
    assert "cannot manage" in refused.rows[0].errors[0]
    with pytest.raises(PermissionDenied):
        svc.students.class_list(dawit, school["8B"].id)
    teacher = svc.staff.create(admin, "Hana Girma", "hana", "temporary1", ["teacher"])
    with pytest.raises(PermissionDenied):
        svc.students.import_roster(teacher, rows(("1", "Abebe", "M", "8A")))


def test_import_needs_a_current_year(svc, admin):
    with pytest.raises(ValidationFailed, match="academic year"):
        svc.students.import_roster(admin, rows(("1", "Abebe", "M", "8A")))


# ------------------------------------------------------------ class changes


def test_transfer_keeps_history_and_takes_the_next_free_number(svc, admin, school):
    svc.students.import_roster(admin, rows(("1", "Abebe", "M", "8A"), ("1", "Sara", "F", "8B")), commit=True)
    abebe = svc.students.class_list(admin, school["8A"].id)[1][0].student
    moved = svc.students.transfer(admin, abebe.id, school["8B"].id)
    assert moved.roster_no == 2
    assert svc.students.class_list(admin, school["8A"].id)[1] == []
    with pytest.raises(ValidationFailed):
        svc.students.transfer(admin, abebe.id, school["8B"].id)


def test_withdrawn_students_leave_the_list_and_cannot_sign_in(svc, admin, school):
    signed_in_mode(svc, admin)
    svc.students.import_roster(admin, rows(("1", "Abebe", "M", "8A")), commit=True)
    abebe = svc.students.class_list(admin, school["8A"].id)[1][0].student
    [card] = svc.students.issue_cards(admin, school["8A"].id)
    token, _, _ = svc.student_auth.login(card.login_id, card.password)
    svc.students.withdraw(admin, abebe.id)
    assert svc.students.class_list(admin, school["8A"].id)[1] == []
    with pytest.raises(AuthenticationFailed):
        svc.student_auth.authenticate(token)
    with pytest.raises(AuthenticationFailed):
        svc.student_auth.login(card.login_id, card.password)
    with pytest.raises(NotFound):
        svc.students.withdraw(admin, abebe.id)


def test_update_student_details(svc, admin, school):
    svc.students.import_roster(admin, rows(("1", "Abebe", "M", "8A")), commit=True)
    abebe = svc.students.class_list(admin, school["8A"].id)[1][0].student
    updated = svc.students.update(admin, abebe.id, {"full_name": "Abebe Kebede", "sex": "male"})
    assert updated.full_name == "Abebe Kebede"
    with pytest.raises(ValidationFailed):
        svc.students.update(admin, abebe.id, {"password_hash": "x"})


# --------------------------------------------------------- student sign-in


def test_students_sign_in_with_their_id_and_choose_their_own_password(svc, admin, school):
    svc.students.import_roster(admin, rows(("1", "Abebe", "M", "8A"), ("2", "Sara", "F", "8A")), commit=True)
    class_id = school["8A"].id
    cards = svc.students.issue_cards(admin, class_id)
    assert [c.roster_no for c in cards] == [1, 2] and [c.login_id for c in cards] == ["100001", "100002"]
    assert all(len(c.password) == 6 for c in cards)
    abebe = cards[0].student

    token, student, section = svc.student_auth.login("100001", cards[0].password)
    assert student.id == abebe.id and section.id == class_id
    assert svc.student_auth.must_change_password(abebe.id)
    with pytest.raises(PermissionDenied, match="own password"):
        svc.student_auth.learner(token=token)                     # nothing else until they choose a password
    with pytest.raises(ValidationFailed):
        svc.student_auth.change_password(token, cards[0].password, "short")
    with pytest.raises(ValidationFailed):
        svc.student_auth.change_password(token, cards[0].password, "100001")      # not the ID itself
    with pytest.raises(AuthenticationFailed):
        svc.student_auth.change_password(token, "not-the-card", "my-secret-7")
    svc.student_auth.change_password(token, cards[0].password, "my-secret-7")
    learner = svc.student_auth.learner(token=token)
    assert learner.student_id == abebe.id and learner.class_section_id == class_id
    with pytest.raises(AuthenticationFailed):
        svc.student_auth.login("100001", cards[0].password)       # the card's password is used up
    svc.student_auth.login("100001", "my-secret-7")

    # Reprinting a card resets a forgotten password and ends open sessions.
    [new_card] = svc.students.issue_cards(admin, class_id, [abebe.id])
    assert new_card.login_id == "100001"                          # the ID stays the same
    with pytest.raises(AuthenticationFailed):
        svc.student_auth.authenticate(token)
    svc.student_auth.login("100001", new_card.password)
    assert svc.student_auth.must_change_password(abebe.id)


def test_wrong_passwords_lock_the_student_for_a_while(svc, admin, school, clock):
    svc.students.import_roster(admin, rows(("1", "Abebe", "M", "8A")), commit=True)
    [card] = svc.students.issue_cards(admin, school["8A"].id)
    for _ in range(MAX_FAILED_LOGINS):
        with pytest.raises(AuthenticationFailed, match="Wrong student ID or password"):
            svc.student_auth.login(card.login_id, "wrong-one")
    with pytest.raises(AuthenticationFailed, match="Too many"):
        svc.student_auth.login(card.login_id, card.password)
    clock.t += LOCKOUT_SECONDS + 1
    svc.student_auth.login(card.login_id, card.password)


def test_unknown_ids_and_students_without_a_card_cannot_sign_in(svc, admin, school):
    svc.students.import_roster(admin, rows(("1", "Abebe", "M", "8A")), commit=True)
    for login_id in ("100001", "999999", "abebe", ""):           # no card printed yet, unknown, not an ID
        with pytest.raises(AuthenticationFailed, match="Wrong student ID or password"):
            svc.student_auth.login(login_id, "anything")


def test_teachers_cannot_print_cards_for_other_classes(svc, admin, school):
    svc.students.import_roster(admin, rows(("1", "Sara", "F", "8B")), commit=True)
    with pytest.raises(PermissionDenied):
        svc.students.issue_cards(school["dawit"], school["8B"].id)
    svc.students.update(admin, svc.students.class_list(admin, school["8B"].id)[1][0].student.id,
                        {"guardian_name": "Ali Mohammed", "guardian_phone": "0911234567"})
    lab = svc.staff.create(admin, "Lab Assistant", "lab", "temporary1", ["lab_coordinator"])
    # The lab coordinator sees the list to print cards, without guardians' details.
    [entry] = svc.students.class_list(lab, school["8B"].id)[1]
    assert entry.student.full_name == "Sara" and entry.student.guardian_phone == "" and entry.student.guardian_name == ""
    assert len(svc.students.issue_cards(lab, school["8B"].id)) == 1


def test_anonymous_class_choice(svc, admin, school):
    assert [c.label for c in svc.student_auth.current_classes()] == ["8A", "8B"]
    learner = svc.student_auth.learner(class_id=school["8B"].id)
    assert learner.class_section_id == school["8B"].id and learner.student_id is None
    assert svc.student_auth.learner() is None
    with pytest.raises(NotFound):
        svc.student_auth.learner(class_id="nope")


# --------------------------------------------------------------------- CSV


def test_csv_with_excel_quirks():
    data = "\ufeffRoster No;Full Name;Sex;Class;Phone\n1;Abebe Kebede;M;8A;0911234567\n\n2;\"Sara, Ali\";F;8A;\n"
    parsed = parse_roster_csv(data.encode("utf-8"))
    assert [(r.line, r.roster_no, r.full_name, r.class_label) for r in parsed] == [
        (2, "1", "Abebe Kebede", "8A"), (4, "2", "Sara, Ali", "8A"),
    ]
    assert parsed[0].guardian_phone == "0911234567"


def test_csv_amharic_headers_and_template():
    parsed = parse_roster_csv("ተ.ቁ,ሙሉ ስም,ጾታ,ክፍል\n1,አበበ ከበደ,ወ,8A\n".encode())
    assert parsed[0].full_name == "አበበ ከበደ"
    assert parse_roster_csv(TEMPLATE.encode())[0].full_name == "Abebe Kebede"


def test_csv_errors_are_clear():
    with pytest.raises(ValidationFailed, match="name the columns"):
        parse_roster_csv(b"a,b\n1,2\n")
    with pytest.raises(ValidationFailed, match="CSV UTF-8"):
        parse_roster_csv("roster_no,full_name\n1,Abebe\n".encode("utf-16"))
    with pytest.raises(ValidationFailed, match="empty"):
        parse_roster_csv(b"\n\n")
