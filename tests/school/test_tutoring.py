"""Tutoring groups: a teacher's own groups, guest learners, joining with a code, and what the school sees."""

import pytest

from studyassistant.application.school.learning import AssignmentInput
from studyassistant.application.school.students import RosterRow
from studyassistant.domain.errors import AuthenticationFailed, Conflict, NotFound, PermissionDenied

from .test_api import admin_token, auth, client, student_session  # noqa: F401 (fixtures)
from .test_learning import school, svc  # noqa: F401 (fixtures)


@pytest.fixture
def tutoring(svc, school):  # noqa: F811
    admin, b = school["admin"], school["7B"]
    svc.academic.update_school(admin, {"tutoring_allowed": True})
    svc.students.import_roster(admin, [RosterRow(2, "1", "Kebede", "M")], class_id=b.id, commit=True)
    cards = {c.student.full_name: c for k in (school["7A"], b) for c in svc.students.issue_cards(admin, k.id)}
    group = svc.tutoring.create(school["teacher"], "Saturday maths", "7")
    return {**school, "cards": cards, "group": group}


def signed_in(svc, card, password="my-secret-7"):  # noqa: F811
    """A student signs in with their card and chooses their own password."""
    token, _, _ = svc.student_auth.login(card.login_id, card.password)
    svc.student_auth.change_password(token, card.password, password)
    return token


def test_a_group_is_the_tutors_alone_and_stays_out_of_school_records(svc, tutoring, clock):
    admin, teacher, group = tutoring["admin"], tutoring["teacher"], tutoring["group"]
    assert group.is_group and group.label == "Saturday maths" and len(group.join_code) == 6
    year = group.academic_year_id

    assert [c.label for c in svc.academic.classes(year)] == ["7A", "7B"]             # school lists skip groups
    assert group.id not in {c.id for c in svc.academic.my_classes(teacher, year)}
    assert [g.id for g in svc.tutoring.my_groups(teacher)] == [group.id]
    assert [(g.group.title, g.tutor, g.members) for g in svc.tutoring.all_groups(admin)] == [("Saturday maths", "Dawit Bekele", 0)]

    with pytest.raises(PermissionDenied):                         # even the director does not look inside
        svc.tutoring.members(admin, group.id)
    with pytest.raises(PermissionDenied):
        svc.learning.class_units(admin, group.id)
    with pytest.raises(PermissionDenied):
        svc.students.class_list(admin, group.id)
    with pytest.raises(NotFound):
        svc.academic.set_homeroom(admin, group.id, teacher.id)
    with pytest.raises(NotFound):
        svc.gradebook.subjects(teacher, group.id)
    with pytest.raises(NotFound):
        svc.report_cards.for_class(admin, group.id)
    with pytest.raises(Conflict):
        svc.students.issue_cards(teacher, group.id)              # school students keep their school card

    svc.learning.create_assignment(teacher, group.id, AssignmentInput("section", "g7:u1", section_id="g7:u1:s1.1"))
    assert len(svc.learning.assignments(teacher, group.id)) == 1

    svc.academic.update_school(admin, {"tutoring_allowed": False})
    with pytest.raises(Conflict, match="turned off"):
        svc.tutoring.create(teacher, "Another", "7")
    with pytest.raises(Conflict, match="turned off"):
        svc.tutoring.find(group.join_code)


def test_guest_learners_sign_in_to_the_group_and_are_not_the_schools_students(svc, tutoring):
    admin, teacher, group = tutoring["admin"], tutoring["teacher"], tutoring["group"]
    issued = svc.tutoring.add_guest(teacher, group.id, "Liya Tesfaye", "0911 223344")
    assert issued.roster_no == 1 and issued.login_id.isdigit() and len(issued.password) == 6

    token, student, section = svc.student_auth.login(issued.login_id, issued.password)
    assert section.id == group.id and student.full_name == "Liya Tesfaye"     # lands in the group: no school class
    assert svc.student_auth.must_change_password(student.id)
    assert svc.system.former_students(admin) == []                    # not listed with the school's students
    _, members = svc.tutoring.members(teacher, group.id)
    assert [(m.entry.student.full_name, m.guest) for m in members] == [("Liya Tesfaye", True)]

    again = svc.tutoring.new_guest_password(teacher, group.id, issued.student.id)
    with pytest.raises(AuthenticationFailed):
        svc.student_auth.authenticate(token)                          # the old session ends with the old password
    svc.student_auth.login(issued.login_id, again.password)
    with pytest.raises(NotFound):
        svc.tutoring.new_guest_password(teacher, group.id, "someone")

    svc.tutoring.remove_member(teacher, group.id, issued.student.id)
    assert svc.tutoring.ctx.students.get(issued.student.id) is None             # a guest in no group is deleted
    assert svc.tutoring.members(teacher, group.id)[1] == []
    assert svc.tutoring.all_groups(admin)[0].members == 0


def test_school_students_join_with_the_code_after_signing_in(svc, tutoring):
    admin, teacher, group, cards = tutoring["admin"], tutoring["teacher"], tutoring["group"], tutoring["cards"]
    b = tutoring["7B"]

    found, tutor = svc.tutoring.find(group.join_code)
    assert (found.id, tutor) == (group.id, "Dawit Bekele")
    with pytest.raises(NotFound):
        svc.tutoring.find("000000")
    first, _, _ = svc.student_auth.login(cards["Kebede"].login_id, cards["Kebede"].password)
    with pytest.raises(PermissionDenied, match="own password"):
        svc.tutoring.join(first, group.join_code)                     # first the student's own password
    svc.student_auth.change_password(first, cards["Kebede"].password, "kebede-pass")

    token, student, section = svc.tutoring.join(first, group.join_code)
    assert section.id == group.id and svc.student_auth.authenticate(token)[1].id == group.id
    with pytest.raises(AuthenticationFailed):
        svc.student_auth.authenticate(first)                          # the session moved into the group
    token, _, _ = svc.tutoring.join(token, group.join_code)           # joining twice is fine
    assert [c.label for c in svc.student_auth.classes_of(student.id)] == ["7B", "Saturday maths"]
    back, _, at = svc.student_auth.switch_class(token, b.id)
    assert at.id == b.id
    with pytest.raises(NotFound):
        svc.student_auth.switch_class(back, tutoring["7A"].id)        # not their class
    token = back
    _, members = svc.tutoring.members(teacher, group.id)
    assert [(m.entry.student.full_name, m.guest, m.school_class) for m in members] == [("Kebede", False, "7B")]
    assert [e.student.full_name for e in svc.students.class_list(admin, b.id)[1]] == ["Kebede"]   # still in 7B

    # Dawit teaches 7A: his own students may join only if the school allows it.
    sara = signed_in(svc, cards["Sara"])
    with pytest.raises(PermissionDenied, match="own teacher"):
        svc.tutoring.join(sara, group.join_code)
    svc.academic.update_school(admin, {"tutoring_own_students": True})
    svc.tutoring.join(sara, group.join_code)

    old = group.join_code
    svc.tutoring.new_code(teacher, group.id)
    with pytest.raises(NotFound):
        svc.tutoring.find(old)
    assert len(svc.tutoring.members(teacher, group.id)[1]) == 2                     # members stay

    svc.tutoring.delete(teacher, group.id)
    assert svc.tutoring.my_groups(teacher) == []
    assert [e.student.full_name for e in svc.students.class_list(admin, b.id)[1]] == ["Kebede"]
    assert [c.label for c in svc.student_auth.classes_of(student.id)] == ["7B"]
    svc.student_auth.authenticate(token)                              # the school-class session goes on


def test_tutoring_over_http(client, admin_token):  # noqa: F811
    h = auth(admin_token)
    assert client.patch("/api/school", json={"tutoring_allowed": True}, headers=h).json()["settings"]["tutoring_allowed"]
    year = client.post("/api/school/years", json={"ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30",
                                                   "make_current": True}, headers=h)
    assert year.status_code == 201, year.text
    made = client.post("/api/school/tutoring-groups", json={"title": "Exam revision", "grade": "8"}, headers=h)
    assert made.status_code == 201, made.text
    group = made.json()
    assert group["group"] and group["label"] == "Exam revision"

    guest = client.post(f"/api/school/tutoring-groups/{group['id']}/guests", json={"full_name": "Liya Tesfaye"}, headers=h)
    assert guest.status_code == 201 and guest.headers["cache-control"] == "no-store"
    detail = client.get(f"/api/school/tutoring-groups/{group['id']}", headers=h).json()
    assert [m["full_name"] for m in detail["members"]] == ["Liya Tesfaye"] and detail["members"][0]["guest"]
    assert client.get("/api/school/classes?mine=true&groups=true", headers=h).json()["classes"][-1]["id"] == group["id"]
    assert client.get("/api/school/classes", headers=h).json()["classes"] == []
    assert client.get("/api/school/tutoring-groups/all", headers=h).json()["groups"][0]["guests"] == 1

    found = client.get(f"/api/student/groups/{group['join_code']}")
    assert found.status_code == 200 and found.json()["group"]["label"] == "Exam revision"
    token = student_session(client, guest.json())
    assert client.get("/api/student/me", headers={"X-Student-Token": token}).json()["class"]["group"]
    assert client.get("/api/student/groups/123").status_code == 404
