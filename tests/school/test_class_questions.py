"""Questions for the teacher: asking, answering once for the class, and who sees what."""

import json

import pytest

from studyassistant.application.school.academic import ec_date
from studyassistant.application.school.insights import Period
from studyassistant.application.school.students import Learner
from studyassistant.domain.errors import Conflict, NotFound, PermissionDenied, ValidationFailed
from studyassistant.domain.school.class_questions import MAX_WAITING, Answer, ClassQuestion, by_answer

from .test_api import admin_token, auth, client, student_session  # noqa: F401 (fixtures)
from .test_learning import school, svc  # noqa: F401 (fixtures)

SETS, RELATIONS = "g7:u1:s1.1", "g7:u1:s1.2"


@pytest.fixture
def lab(svc, school, clock):  # noqa: F811
    """7A with Abebe and Sara signed in; ``ask`` sends a question a minute after the last one."""
    abebe, sara = Learner(school["7A"].id, school["abebe"].id), Learner(school["7A"].id, school["sara"].id)

    def ask(who, text, section=SETS):
        clock.t += 60
        return svc.class_questions.ask(who, "g7:u1", section, text)

    return {**school, "ask": ask, "Abebe": abebe, "Sara": sara}


# ------------------------------------------------------------------ rules

def test_texts_are_tidied_and_limited():
    q = ClassQuestion("q", "c", "s", "u", None, "  Why   is this\n\n so? ", 0)
    assert q.text == "Why is this\n\nso?"
    for bad in ("", "Why?", "x" * 501):
        with pytest.raises(ValidationFailed):
            ClassQuestion("q", "c", "s", "u", None, bad, 0)
    for bad in ("   ", "x" * 2001):
        with pytest.raises(ValidationFailed):
            Answer("a", bad, True, None, 0)


def test_the_same_question_from_several_students_reads_once():
    answer = Answer("a", "It has no elements.", True, None, 9)
    asked = [ClassQuestion(str(n), "c", str(n), "u", None, text, n)
             for n, text in enumerate(["What is an empty set?", "what is an  empty set", "Is zero a set?"])]
    [together] = by_answer([ClassQuestion(**{**q.__dict__, "answer": answer}) for q in asked] + [asked[0]])
    assert len(together.questions) == 3 and together.texts == ["what is an empty set", "Is zero a set?"]


# ---------------------------------------------------------------- students

def test_only_signed_in_students_ask_about_lessons_open_to_them(svc, lab):  # noqa: F811
    q = lab["ask"](lab["Abebe"], "What is an empty set?")
    assert (q.unit_id, q.section_id, q.class_section_id) == ("g7:u1", SETS, lab["7A"].id)
    assert lab["ask"](lab["Abebe"], "What is this unit for?", section=None).section_id is None
    for nobody in (None, Learner(lab["7A"].id)):
        with pytest.raises(PermissionDenied):
            svc.class_questions.ask(nobody, "g7:u1", SETS, "What is an empty set?")
        with pytest.raises(PermissionDenied):
            svc.class_questions.mine(nobody)
    with pytest.raises(NotFound):
        lab["ask"](lab["Abebe"], "What is an integer?", section="g7:u2:s2.1")      # another unit's section
    svc.learning.set_unit_hidden(lab["teacher"], lab["7A"].id, "g7:u1", True)
    with pytest.raises(NotFound):
        lab["ask"](lab["Abebe"], "What is an empty set?")


def test_a_student_has_a_few_questions_waiting_and_can_take_one_back(svc, lab):  # noqa: F811
    asked = [lab["ask"](lab["Abebe"], f"Question number {n}") for n in range(MAX_WAITING)]
    with pytest.raises(Conflict, match="waiting"):
        lab["ask"](lab["Abebe"], "One too many?")
    lab["ask"](lab["Sara"], "Sara still can?")

    with pytest.raises(NotFound):
        svc.class_questions.take_back(lab["Sara"], asked[0].id)         # not hers
    svc.class_questions.take_back(lab["Abebe"], asked[0].id)
    svc.class_questions.answer(lab["teacher"], [asked[1].id], "Yes.", True)
    with pytest.raises(Conflict):
        svc.class_questions.take_back(lab["Abebe"], asked[1].id)        # answered: it is the class's now
    lab["ask"](lab["Abebe"], "Now there is room")
    lab["ask"](lab["Abebe"], "And for one more")
    assert len(svc.class_questions.mine(lab["Abebe"]).waiting) == MAX_WAITING


def test_the_class_reads_what_was_answered_for_it(svc, lab):  # noqa: F811
    mine, hers = lab["ask"](lab["Abebe"], "What is an empty set?"), lab["ask"](lab["Sara"], "I failed. What now?", RELATIONS)
    teacher, q = lab["teacher"], svc.class_questions
    assert q.mine(lab["Sara"]).from_class == []                          # nothing before the teacher answers

    q.answer(teacher, [mine.id], "A set with no elements.", True)
    q.answer(teacher, [hers.id], "Come and see me.", False)
    [seen] = q.mine(lab["Sara"]).from_class
    assert seen.answer.text == "A set with no elements."
    assert [a.answer.text for a in q.mine(lab["Sara"]).answered] == ["Come and see me."]
    assert q.mine(lab["Abebe"]).from_class == []                         # the private answer stays private
    assert q.answered_about(lab["Abebe"], "g7:u1", RELATIONS) == []
    assert len(q.answered_about(lab["Abebe"], "g7:u1", SETS)) == len(q.answered_about(lab["Abebe"], "g7:u1", None)) == 1
    assert q.mine(Learner(lab["7B"].id, "someone")).from_class == []     # another class

    q.edit_answer(teacher, hers.id, "Try exercise 1.2 first.", True)     # now for everyone
    assert [a.answer.text for a in q.mine(lab["Abebe"]).from_class] == ["Try exercise 1.2 first."]


def test_a_private_answer_to_several_shows_each_student_only_their_own_question(svc, lab):  # noqa: F811
    ids = [lab["ask"](lab["Abebe"], "Why did I get 3?").id, lab["ask"](lab["Sara"], "Why did I get 4?").id]
    svc.class_questions.answer(lab["teacher"], ids, "Check the signs.", False)
    [answered] = svc.class_questions.mine(lab["Sara"]).answered
    assert answered.texts == ["Why did I get 4?"]


# ----------------------------------------------------------------- teacher

def test_the_inbox_and_answering_similar_questions_together(svc, lab, engine):  # noqa: F811
    first = lab["ask"](lab["Sara"], "What is a relation?", RELATIONS)
    a = lab["ask"](lab["Abebe"], "What is an empty set?")
    b = lab["ask"](lab["Sara"], "Is the empty set a set?")
    later = lab["ask"](lab["Abebe"], "Relations again, please", RELATIONS)
    teacher, q = lab["teacher"], svc.class_questions

    box = q.inbox(teacher, lab["7A"].id)
    assert [[x.id for x in group] for group in box.waiting] == [[first.id, later.id], [a.id, b.id]]
    assert box.names[lab["abebe"].id] == "Abebe" and box.answered == []
    assert [(c.label, n) for c, n in q.waiting(teacher)] == [("7A", 4)]

    q.answer(teacher, [a.id, b.id, a.id], "Yes, a set with no elements.", True)
    box = q.inbox(teacher, lab["7A"].id)
    assert [len(x.questions) for x in box.answered] == [2] and q.waiting(teacher)[0][1] == 2
    assert box.teachers == {teacher.id: "Dawit Bekele"}
    with pytest.raises(Conflict):
        q.answer(teacher, [later.id, a.id], "Too late", True)            # a colleague was first: nothing is saved
    assert q.waiting(teacher)[0][1] == 2
    q.edit_answer(teacher, a.id, "Yes: a set with nothing in it.", True)
    assert {x.answer.text for x in svc.class_questions.ctx.class_questions.list(lab["7A"].id) if x.answer} \
        == {"Yes: a set with nothing in it."}
    with pytest.raises(Conflict):
        q.edit_answer(teacher, first.id, "No answer to edit", True)
    for bad in ([], [str(n) for n in range(51)]):
        with pytest.raises(ValidationFailed):
            q.answer(teacher, bad, "Yes", True)


def test_a_removed_question_stays_in_the_log_without_its_words(svc, lab):  # noqa: F811
    q = lab["ask"](lab["Abebe"], "Something rude about Sara")
    svc.class_questions.remove(lab["teacher"], q.id)
    assert svc.class_questions.inbox(lab["teacher"], lab["7A"].id).waiting == []
    assert svc.class_questions.mine(lab["Abebe"]).waiting == []
    entries = svc.audit.recent(lab["admin"], limit=50)
    entry = next(e for e in entries if e.action == "class_question.removed")
    assert entry.target_id == q.id and "rude" not in str(entries)


def test_only_teachers_of_the_class_answer(svc, lab):  # noqa: F811
    admin, teacher, q = lab["admin"], lab["teacher"], lab["ask"](lab["Abebe"], "What is an empty set?")
    stranger = svc.staff.create(admin, "Hana Girma", "hana", "temporary1", ["teacher"])
    coordinator = svc.staff.create(admin, "Yared Lemma", "yared", "temporary1", ["lab_coordinator"])
    for who in (stranger, coordinator):
        for call in (lambda: svc.class_questions.inbox(who, lab["7A"].id),
                     lambda: svc.class_questions.answer(who, [q.id], "Yes", True),
                     lambda: svc.class_questions.edit_answer(who, q.id, "Yes", True),
                     lambda: svc.class_questions.remove(who, q.id)):
            with pytest.raises(PermissionDenied):
                call()
    assert svc.class_questions.waiting(stranger) == []
    with pytest.raises(PermissionDenied):
        svc.class_questions.waiting(coordinator)

    svc.staff.assign(admin, teacher.id, lab["7B"].id, svc.academic.subjects()[0].id)
    other = svc.class_questions.ask(Learner(lab["7B"].id, lab["sara"].id), "g7:u1", SETS, "And in our class?")
    with pytest.raises(ValidationFailed, match="one class"):
        svc.class_questions.answer(teacher, [q.id, other.id], "Yes", True)


def test_a_tutoring_group_is_between_its_tutor_and_its_members(svc, lab):  # noqa: F811
    admin, teacher = lab["admin"], lab["teacher"]
    svc.academic.update_school(admin, {"tutoring_allowed": True})
    group = svc.tutoring.create(teacher, "Saturday maths", "7")
    guest = svc.tutoring.add_guest(teacher, group.id, "Liya Tesfaye", "").student
    q = lab["ask"](Learner(group.id, guest.id), "What is a set?")
    assert [(c.label, n) for c, n in svc.class_questions.waiting(teacher)] == [("Saturday maths", 1)]
    assert svc.class_questions.waiting(admin) == []
    with pytest.raises(PermissionDenied):
        svc.class_questions.answer(admin, [q.id], "Yes", True)
    svc.class_questions.answer(teacher, [q.id], "A collection.", True)
    assert svc.class_questions.mine(lab["Abebe"]).from_class == []

    svc.tutoring.remove_member(teacher, group.id, guest.id)              # a guest in no group is deleted
    assert svc.class_questions.inbox(teacher, group.id).answered == []


# ----------------------------------------------------------------- privacy

def test_deleting_a_student_deletes_their_questions(svc, lab, engine):  # noqa: F811
    hers, waiting = lab["ask"](lab["Sara"], "Sara asks this"), lab["ask"](lab["Sara"], "Sara waits for this")
    his = lab["ask"](lab["Abebe"], "Abebe asks this")
    svc.class_questions.answer(lab["teacher"], [hers.id], "Dear Sara, yes.", False)
    svc.class_questions.answer(lab["teacher"], [his.id], "Yes.", True)
    svc.system.delete_student(lab["admin"], lab["sara"].id)
    left = "\n".join(line for line in engine._conn.iterdump() if "audit_log" not in line)
    assert lab["sara"].id not in left and "Sara" not in left and waiting.id not in left
    assert "Abebe asks this" in left


def test_old_questions_lose_their_student(svc, lab, engine):  # noqa: F811
    old, new = lab["ask"](lab["Abebe"], "From long ago"), lab["ask"](lab["Abebe"], "From this year")
    engine.execute("UPDATE class_questions SET asked_at = ? WHERE id = ?", (Period(ec_date("2016-05-01")).bounds()[0], old.id))
    engine.execute("UPDATE class_questions SET asked_at = ? WHERE id = ?", (Period(ec_date("2019-05-01")).bounds()[0], new.id))
    svc.system.apply_retention()
    assert [q.student_id for q in svc.class_questions.ctx.class_questions.list(lab["7A"].id)] == [None, lab["abebe"].id]


def test_exports_do_not_carry_questions(svc, lab):  # noqa: F811
    lab["ask"](lab["Abebe"], "A very private worry")
    sheets = svc.system.students_sheets(lab["admin"], [("7A", svc.students.class_list(lab["admin"], lab["7A"].id)[1])])
    assert "worry" not in str(sheets) + str(svc.system.anonymous_usage(lab["admin"], Period()))


# --------------------------------------------------------------- over HTTP

@pytest.fixture
def web(client, admin_token):  # noqa: F811
    h = auth(admin_token)
    year = client.post("/api/school/years", headers=h, json={
        "ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30"}).json()["id"]
    a = client.post("/api/school/classes", headers=h, json={"academic_year_id": year, "grade": "7", "name": "A"}).json()["id"]
    client.post("/api/school/students/import?commit=true", headers=h,
                content="roster_no,full_name,class\n1,Abebe Kebede,7A\n2,Sara Ali,7A\n".encode())
    cards = client.post(f"/api/school/classes/{a}/cards", headers=h).json()["cards"]
    abebe, sara = ({"X-Student-Token": student_session(client, c)} for c in cards)
    return {"h": h, "a": a, "abebe": abebe, "sara": sara}


def test_from_question_to_answer_over_http(client, web):  # noqa: F811
    h, a, abebe, sara = web["h"], web["a"], web["abebe"], web["sara"]
    ask = {"unit_id": "g7-math:u1", "section_id": "g7-math:u1:s1.1", "text": "What is an empty set?"}
    assert client.post("/api/student/questions", json=ask).status_code == 403                     # nobody signed in
    assert client.post("/api/student/questions", headers={"X-Class-Id": a}, json=ask).status_code == 403
    assert client.post("/api/student/questions", headers=abebe, json={**ask, "text": "Why?"}).status_code == 422
    asked = client.post("/api/student/questions", headers=abebe, json=ask)
    assert asked.status_code == 201 and asked.json()["section"]["number"] == "1.1"
    qid = asked.json()["id"]
    assert client.delete(f"/api/student/questions/{qid}", headers=sara).status_code == 404

    assert client.get(f"/api/school/questions/classes/{a}").status_code == 401
    assert client.get("/api/school/questions/waiting", headers=h).json()["classes"][0]["waiting"] == 1
    [lesson] = client.get(f"/api/school/questions/classes/{a}", headers=h).json()["waiting"]
    assert lesson["questions"][0]["student"] == "Abebe Kebede" and lesson["questions"][0]["asked"]["label_am"]
    assert client.post("/api/school/questions/answers", headers=h, json={
        "question_ids": [qid], "answer": "A set with no elements."}).status_code == 204            # whole class by default

    seen = client.get("/api/student/questions", headers=sara)
    assert seen.headers["cache-control"] == "no-store"
    [shared] = seen.json()["from_class"]
    assert shared["answer"] == "A set with no elements." and shared["questions"] == ["What is an empty set?"]
    about = client.get("/api/student/questions/about/g7-math:u1?section_id=g7-math:u1:s1.1", headers=sara).json()
    assert len(about["answered"]) == 1 and about["length"] == [5, 500]
    for told in (json.dumps(seen.json()), json.dumps(about)):              # classmates never learn who asked
        assert "Abebe" not in told and "student" not in told and qid not in told

    assert client.put(f"/api/school/questions/{qid}/answer", headers=h,
                      json={"answer": "Only for you", "whole_class": False}).status_code == 204
    assert client.get("/api/student/questions", headers=sara).json()["from_class"] == []
    assert client.get("/api/student/questions", headers=abebe).json()["answered"][0]["answer"] == "Only for you"
    assert client.delete(f"/api/school/questions/{qid}", headers=h).status_code == 204
    assert client.get("/api/student/questions", headers=abebe).json() == {"waiting": [], "answered": [], "from_class": []}


def test_closed_while_an_exam_runs(client, web):  # noqa: F811
    h, abebe = web["h"], web["abebe"]
    ids = []
    for n in range(3):
        q = client.post("/api/school/question-bank/units/g7-math:u1/questions", headers=h, json={
            "question": f"What is {n} + {n}?", "options": [str(2 * n + k) for k in range(4)], "answer_index": 0}).json()
        client.post(f"/api/school/question-bank/questions/{q['id']}/review", headers=h, json={"approve": True})
        ids.append(q["id"])
    made = client.post("/api/school/contests", headers=h, json={
        "title": "Unit 1 test", "class_ids": [web["a"]], "question_ids": ids, "duration_minutes": 20, "starts_in_minutes": 0,
        "exam_mode": True})
    assert made.status_code == 201, made.text
    ask = {"unit_id": "g7-math:u1", "text": "What is the answer to A?"}
    assert client.post("/api/student/questions", headers=abebe, json=ask).status_code == 409
    assert client.get("/api/student/questions", headers=abebe).status_code == 409
    assert client.get("/api/student/questions/about/g7-math:u1", headers=abebe).status_code == 409
