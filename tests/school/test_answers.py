"""Teachers look at the answers to class work and leave a student a short note."""

import pytest

from studyassistant.application.school.answers import Mark
from studyassistant.application.school.learning import AssignmentInput
from studyassistant.application.school.students import Learner
from studyassistant.domain.errors import NotFound, PermissionDenied, ValidationFailed
from studyassistant.domain.school.learning import Exercise

from .test_api import admin_token, auth, client, student_session  # noqa: F401 (fixtures)
from .test_learning import approve_questions, school, svc  # noqa: F401 (fixtures)
from .test_my_work import SUM, abebe, db, do_exercise, take_quiz  # noqa: F401 (fixtures)


@pytest.fixture
def sums(svc, school):  # noqa: F811
    return svc.learning.create_assignment(school["teacher"], school["7A"].id, AssignmentInput(
        "exercises", "g7:u1", "Sums", "g7:u1:s1.1", exercises=(SUM, Exercise("Why?", "2."))))


def test_the_teacher_sees_each_answer_and_a_shared_mistake(svc, school, db, sums, clock):  # noqa: F811
    me, sara = abebe(school), Learner(school["7A"].id, school["sara"].id)
    for who in (me, sara):
        do_exercise(db, who, answer="13", correct=False)                # both added instead of multiplying
    do_exercise(db, me, Exercise("Why?", "2."), "because", None, checked_by="model", right_text="It is so")
    board = svc.answers.board(school["teacher"], sums.id)
    first, second = board.items
    assert (first.label, first.right, first.answered, first.common_wrong, first.common_wrong_count) == ("1.", 0, 2, "13", 2)
    rows = {r.enrolled.student.full_name: r.answers for r in board.rows}
    assert (rows["Abebe"][first.key].mark, rows["Abebe"][first.key].given, rows["Abebe"][first.key].right) == (Mark.WRONG, "13", "42")
    assert rows["Abebe"][second.key].mark == Mark.UNSURE and second.key not in rows["Sara"]
    clock.t += 60
    do_exercise(db, sara)
    row = next(r for r in svc.answers.board(school["teacher"], sums.id).rows if r.enrolled.student.full_name == "Sara")
    assert (row.answers[first.key].mark, row.answers[first.key].tries) == (Mark.RIGHT, 2)


def test_a_quiz_shows_the_best_attempt_and_an_empty_answer(svc, school, db):  # noqa: F811
    approve_questions(svc, school["admin"])
    work = svc.learning.create_assignment(school["teacher"], school["7A"].id, AssignmentInput("quiz", "g7:u1"))
    take_quiz(db, abebe(school), [1, 1, None], work.id)
    take_quiz(db, abebe(school), [1, 2, 0], work.id)
    take_quiz(db, abebe(school), [0, 1, 2])                             # own practice, not this work
    board = svc.answers.board(school["teacher"], work.id)
    answers = next(r for r in board.rows if r.answers).answers
    assert [answers[i.key].mark for i in board.items] == [Mark.WRONG, Mark.RIGHT, Mark.WRONG]
    assert [answers[i.key].given for i in board.items] == ["2", "2", ""]


def test_a_note_reaches_only_its_student(svc, school, sums, clock):  # noqa: F811
    teacher, me = school["teacher"], abebe(school)
    svc.my_progress.open_home(me)
    clock.t += 60
    svc.answers.write_note(teacher, sums.id, me.student_id, " Multiply, do not add. ")
    [(note, work, name)] = svc.answers.notes_for(me)
    assert (note.text, work.title, name) == ("Multiply, do not add.", "Sums", "Dawit Bekele")
    assert not svc.answers.notes_for(Learner(school["7A"].id, school["sara"].id))
    clock.t += 3600
    assert "note" in [str(n.kind) for n in svc.my_progress.open_home(me).news]
    svc.answers.write_note(teacher, sums.id, me.student_id, "")
    assert not svc.answers.notes_for(me)
    with pytest.raises(NotFound):
        svc.answers.write_note(teacher, sums.id, "nobody", "Hello")
    with pytest.raises(ValidationFailed):
        svc.answers.write_note(teacher, sums.id, me.student_id, "x" * 501)


def test_only_teachers_of_the_class_see_answers(svc, school, sums):  # noqa: F811
    other = svc.staff.create(school["admin"], "Hana Girma", "hana", "temporary1", ["teacher"])
    for call in (lambda: svc.answers.board(other, sums.id), lambda: svc.answers.write_note(other, sums.id, school["abebe"].id, "Hi")):
        with pytest.raises(PermissionDenied):
            call()
    read = svc.learning.create_assignment(school["teacher"], school["7A"].id, AssignmentInput("section", "g7:u1", section_id="g7:u1:s1.1"))
    with pytest.raises(ValidationFailed):
        svc.answers.board(school["teacher"], read.id)


def test_reuse_answers_notes_and_review_over_http(client, admin_token):  # noqa: F811
    h = auth(admin_token)
    year = client.post("/api/school/years", headers=h, json={"ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30"}).json()["id"]
    a, b = (client.post("/api/school/classes", headers=h, json={"academic_year_id": year, "grade": "7", "name": n}).json()["id"] for n in "AB")
    client.post("/api/school/students/import?commit=true", headers=h, content="roster_no,full_name,class\n1,Abebe,7A\n".encode())
    client.patch("/api/school", headers=h, json={"student_mode": "signed_in", "guardian_consent_confirmed": True})
    [card] = client.post(f"/api/school/classes/{a}/cards", headers=h).json()["cards"]
    me = {"X-Student-Token": student_session(client, card)}
    exercise = {"question": "What is 6 × 7?", "type": "open", "label": "1."}
    work = client.post(f"/api/school/classes/{a}/assignments", headers=h, json={
        "kind": "exercises", "unit_id": "g7-math:u1", "section_id": "g7-math:u1:s1.1", "exercises": [exercise], "also_class_ids": [b]}).json()
    [other] = client.get(f"/api/school/classes/{b}/assignments", headers=h).json()["assignments"]
    edited = client.patch(f"/api/school/assignments/{other['id']}", headers=h, json={"title": "Changed", "due_on": "2030-01-10"})
    assert edited.json()["due_on"]["ec"] == "2030-01-10"
    client.post("/api/check", headers=me, json={"unit_id": "g7-math:u1", "section_id": "g7-math:u1:s1.1", "answer": "√36", **exercise})

    board = client.get(f"/api/school/assignments/{work['id']}/answers", headers=h).json()
    [student], [item] = board["students"], board["items"]
    assert student["answers"][item["key"]] == {"mark": "wrong", "given": "√36", "right": "42", "tries": 1, "saved": True}
    sid = client.get(f"/api/school/classes/{a}/students", headers=h).json()["students"][0]["id"]
    assert client.put(f"/api/school/assignments/{work['id']}/notes/{sid}", headers=h, json={"text": "Try again"}).status_code == 200
    assert client.get("/api/student/notes", headers=me).json()["notes"][0]["text"] == "Try again"
    review = client.get("/api/student/review", headers=me).json()
    assert (review["due"], review["later"], review["items"]) == (0, 1, [])
    assert client.get("/api/student/review").status_code == 403
    assert client.get(f"/api/school/assignments/{work['id']}/answers", headers=me).status_code == 401
