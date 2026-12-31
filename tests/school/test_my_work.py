"""A student's own work: to do, overdue, done, and looking back at it."""

import json
import time
from datetime import date, timedelta

import pytest

from studyassistant.application.school.contests import ContestInput
from studyassistant.application.school.learning import AssignmentInput
from studyassistant.application.school.my_work import PAGE
from studyassistant.application.school.students import Learner
from studyassistant.db import Database
from studyassistant.domain.errors import NotFound, PermissionDenied
from studyassistant.domain.school.learning import Exercise
from studyassistant.domain.school.my_work import NOT_ANSWERED, ExerciseTry, Score, by_exercise, exercise_score, period

from .test_api import admin_token, auth, client, student_session  # noqa: F401 (fixtures)
from .test_learning import approve_questions, school, svc  # noqa: F401 (fixtures)
from .test_tutoring import signed_in, tutoring  # noqa: F401 (fixtures)

DAY = 86400
QUESTIONS = [{"question": f"What is {n} + 1?", "options": ["1", "2", "3", "4"], "answer_index": n, "explanation": f"It is {n + 1}.",
              "source": {}, "section_id": "g7:u1:s1.1"} for n in range(3)]
SUM = Exercise("What is 6 × 7?", "1.", "Exercise 1.1", "Work out.")


# ------------------------------------------------------------------ rules

def test_the_history_is_headed_today_this_week_and_by_ethiopian_month():
    wednesday = date(2027, 1, 20)                                     # 12 Tir 2019
    assert period(wednesday, wednesday) == "today"
    assert period(date(2027, 1, 18), wednesday) == "week"
    assert period(date(2027, 1, 17), wednesday) == "2019-05"
    assert period(date(2026, 9, 10), wednesday) == "2018-13"          # Pagume, the year before


def test_an_exercise_answered_right_once_counts_as_right():
    def attempt(key, at, correct, text=""):
        return ExerciseTry(key, "u", "s", "c", at, correct, saved=True, text=text)

    results = by_exercise([attempt("a", 1, False, "5"), attempt("a", 2, True, "6"), attempt("a", 3, False, "7"),
                           attempt("b", 4, None, "in words"), attempt("c", 5, False, "9")])
    assert [(r.correct, r.tries, r.shown.text) for r in results] == [(True, 3, "6"), (None, 1, "in words"), (False, 1, "9")]
    assert exercise_score(results) == Score(1, 2)                      # words are not marked
    assert exercise_score(results[1:2]) is None


# -------------------------------------------------------------- use cases

@pytest.fixture
def db(engine, clock, monkeypatch):
    """What the study assistant records, on the test's clock."""
    monkeypatch.setattr(time, "time", clock.now)
    db = Database(engine)
    db.save_quiz("q1", "g7:u1", "en", QUESTIONS)
    return db


def take_quiz(db, me, chosen, assignment_id=None):
    right = [c == q["answer_index"] for c, q in zip(chosen, QUESTIONS)]
    db.log_attempt("q1", sum(right), 3, me.class_section_id, me.student_id, assignment_id,
                   answers=[("g7:u1:s1.1", r) for r in right], chosen=chosen)


def do_exercise(db, me, e=SUM, answer="42", correct=True, **given):
    given = {"question": e.question, "label": e.label, "context": e.context, "type": e.type, "options": list(e.options),
             "answer": answer, "right_text": "42", "checked_by": "calculator", **given}
    db.log_exercise("g7:u1", correct, me.class_section_id, me.student_id, "g7:u1:s1.1", e.key("g7:u1:s1.1"), given_json=json.dumps(given))


def abebe(school):  # noqa: F811
    return Learner(school["7A"].id, school["abebe"].id)


def kinds(items):
    return [(str(i.kind), i.title, str(i.status)) for i in items]


def test_work_moves_from_to_do_to_overdue_to_done(svc, school, clock, db):  # noqa: F811
    teacher, a, me, today = school["teacher"], school["7A"], abebe(school), clock.today()
    approve_questions(svc, school["admin"])

    def give(kind, days=None, **kw):
        return svc.learning.create_assignment(teacher, a.id, AssignmentInput(
            kind, "g7:u1", title=kw.pop("title", kind), due_on=today + timedelta(days=days) if days is not None else None, **kw))

    late = give("section", -2, section_id="g7:u1:s1.1")
    give("quiz", None)
    first = give("quiz", 1, title="Quiz one")
    give("exercises", 0, section_id="g7:u1:s1.1", exercises=(SUM, Exercise("What is 2 + 2?")))
    give("section", 1, section_id="g7:u1:s1.2", title="for Sara", student_ids=(school["sara"].id,))
    do_exercise(db, me)

    seen = svc.my_work.overview(me)
    assert kinds(seen.todo) == [("exercises", "exercises", "started"), ("quiz", "Quiz one", "todo"), ("quiz", "quiz", "todo")]
    assert seen.todo[0].tried == Score(1, 2)
    assert kinds(seen.overdue) == [("reading", "section", "overdue")] and seen.overdue[0].id == late.id

    svc.learning.complete_section(me, "g7:u1:s1.1")                      # late work is accepted
    clock.t += 60
    take_quiz(db, me, [0, 0, 2], first.id)
    seen = svc.my_work.overview(me)
    assert not seen.overdue and [i.title for i in seen.todo] == ["exercises", "quiz"]    # only the quiz that was taken
    newest = seen.done.items[0]
    assert (newest.title, newest.from_teacher, newest.score) == ("Quiz one", True, Score(2, 3))
    assert {(str(i.kind), i.from_teacher) for i in seen.done.items} == {("quiz", True), ("reading", True), ("exercises", True)}


def test_the_history_tells_own_practice_from_teachers_work_and_comes_in_pages(svc, school, clock, db):  # noqa: F811
    me = abebe(school)
    for _ in range(PAGE + 5):
        clock.t += 60
        take_quiz(db, me, [0, 1, 2])
    do_exercise(db, me)
    do_exercise(db, me, Exercise("What is 2 + 2?"), "5", False)
    page = svc.my_work.overview(me).done
    assert (len(page.items), page.total) == (PAGE, PAGE + 6)
    [day] = [i for i in page.items if i.kind == "exercises"]                    # one entry for the section and day
    assert (day.title, day.score, day.from_teacher) == ("1.1 Intro", Score(1, 2), False)
    rest = svc.my_work.history(me, "quiz", PAGE)
    assert (len(rest.items), rest.total) == (5, PAGE + 5)
    assert svc.my_work.history(Learner(school["7A"].id, school["sara"].id)).total == 0


def test_work_of_groups_and_of_a_hidden_unit(svc, tutoring, clock, db):  # noqa: F811
    teacher, group = tutoring["teacher"], tutoring["group"]
    token, _, _ = svc.tutoring.join(signed_in(svc, tutoring["cards"]["Kebede"]), group.join_code)
    me = svc.student_auth.learner(token)                                       # in the school class or the group: the same page
    school_me = Learner(tutoring["7B"].id, me.student_id)
    reading = svc.learning.create_assignment(teacher, group.id, AssignmentInput("section", "g7:u1", section_id="g7:u1:s1.1"))
    svc.learning.create_assignment(tutoring["admin"], tutoring["7B"].id, AssignmentInput("section", "g7:u2", section_id="g7:u2:s2.1"))
    for learner in (me, school_me):
        assert {i.class_id for i in svc.my_work.overview(learner).todo} == {group.id, tutoring["7B"].id}
    assert svc.my_work.class_of_work(school_me, reading.id) == group.id

    svc.learning.complete_section(Learner(group.id, me.student_id), "g7:u1:s1.1")
    assert svc.learning.student_home(Learner(group.id, me.student_id))[0].status.done     # reading for a group becomes done
    [left] = svc.my_work.overview(me).todo
    assert left.unit.id == "g7:u2" and left.open

    svc.learning.set_unit_hidden(tutoring["admin"], tutoring["7B"].id, "g7:u2", True)
    [left] = svc.my_work.overview(me).todo
    assert not left.open
    with pytest.raises(NotFound):
        svc.my_work.class_of_work(me, left.id)


def test_contests_are_coming_then_taken_or_not_taken(svc, school, clock, db):  # noqa: F811
    approve_questions(svc, school["admin"])
    ids = [q.id for q in svc.my_work.ctx.bank.list("g7:u1")]
    me, sara = abebe(school), Learner(school["7A"].id, school["sara"].id)
    contest = svc.contests.create(school["teacher"], ContestInput("Friday contest", [school["7A"].id], ids, clock.now() + 60, 20, False))
    assert kinds(svc.my_work.overview(me).todo) == [("contest", "Friday contest", "upcoming")]
    clock.t += 61
    view = svc.contests.view(me, contest.id)
    svc.contests.answer(me, contest.id, 0, view.options(0).index(contest.problems[0].answer_index))
    [running] = svc.my_work.overview(me).todo
    assert running.status == "running" and running.score is None                       # nothing is told while it runs
    svc.contests.finish(me, contest.id)
    assert not svc.my_work.overview(me).todo
    [handed_in] = svc.my_work.history(me).items
    assert handed_in.status == "done" and handed_in.score is None and handed_in.open   # the score waits for the end
    clock.t += 3600
    assert [(str(i.status), i.score) for i in svc.my_work.history(me).items] == [("done", Score(1, 3))]
    assert [(str(i.status), i.score) for i in svc.my_work.history(sara).items] == [("not_taken", None)]
    assert not svc.my_work.overview(me).todo


def test_looking_back_at_a_quiz(svc, school, engine, clock, db):  # noqa: F811
    me = abebe(school)
    take_quiz(db, me, [0, 3, NOT_ANSWERED])
    [item] = svc.my_work.history(me).items
    review = svc.my_work.quiz(me, int(item.id))
    assert [(a.right, a.chosen, a.correct) for a in review.answers] == [(0, 0, True), (1, 3, False), (2, NOT_ANSWERED, False)]
    engine.execute("UPDATE quiz_answers SET chosen = NULL")                             # taken before choices were saved
    assert [(a.right, a.chosen, a.correct) for a in svc.my_work.quiz(me, int(item.id)).answers] == [
        (0, None, True), (1, None, False), (2, None, False)]


def test_looking_back_at_exercises_also_at_old_ones(svc, school, clock, db):  # noqa: F811
    me = abebe(school)
    do_exercise(db, me, answer="41", correct=False)
    do_exercise(db, me)
    db.log_exercise("g7:u1", False, me.class_section_id, me.student_id, "g7:u1:s1.1", "unknown")   # before answers were saved
    [item] = svc.my_work.history(me).items
    day, place = item.id.split("~")
    solved, old = svc.my_work.exercises(me, date.fromisoformat(day), place).results
    assert (solved.exercise.question, solved.shown.text, solved.tries, solved.correct) == ("What is 6 × 7?", "42", 2, True)
    assert old.exercise is None and not old.shown.saved and old.correct is False
    with pytest.raises(NotFound):
        svc.my_work.exercises(me, date.fromisoformat(day) - timedelta(days=1), place)


def test_a_student_opens_only_their_own_things(svc, school, clock, db):  # noqa: F811
    approve_questions(svc, school["admin"])
    me, sara = abebe(school), Learner(school["7A"].id, school["sara"].id)
    take_quiz(db, me, [0, 1, 2])
    do_exercise(db, me)
    daily = svc.daily_problem.for_learner(me).daily
    svc.daily_problem.answer(me, daily.id, 0)
    asked = svc.class_questions.ask(me, "g7:u1", None, "What is a set?")
    with pytest.raises(NotFound):
        svc.my_work.question(me, asked.id)                                              # not answered yet
    svc.class_questions.answer(school["teacher"], [asked.id], "A collection.", False)
    ids = {str(i.kind): i.id for i in svc.my_work.history(me).items}
    assert set(ids) == {"quiz", "exercises", "daily", "question"}
    day, place = ids["exercises"].split("~")
    looks = [lambda who: svc.my_work.quiz(who, int(ids["quiz"])), lambda who: svc.my_work.exercises(who, date.fromisoformat(day), place),
             lambda who: svc.my_work.daily(who, ids["daily"]), lambda who: svc.my_work.question(who, ids["question"])]
    for look in looks:
        assert look(me)
        with pytest.raises(NotFound):
            look(sara)
        for nobody in (None, Learner(school["7A"].id)):
            with pytest.raises(PermissionDenied, match="Sign in"):
                look(nobody)
    with pytest.raises(PermissionDenied, match="Sign in"):
        svc.my_work.overview(None)
    targeted = svc.learning.create_assignment(school["teacher"], school["7A"].id, AssignmentInput("quiz", "g7:u1", student_ids=(me.student_id,)))
    with pytest.raises(NotFound):
        svc.my_work.class_of_work(sara, targeted.id)


def test_answers_go_with_the_student_and_after_the_retention_period(svc, school, engine, clock, db):  # noqa: F811
    me, sara = abebe(school), Learner(school["7A"].id, school["sara"].id)
    for who in (me, sara):
        take_quiz(db, who, [0, 1, 1])
        do_exercise(db, who, answer="my secret")
    privacy = svc.my_work.ctx.privacy
    privacy.delete_student(sara.student_id)
    assert engine.fetch_one("SELECT COUNT(*) FROM quiz_answers WHERE chosen IS NOT NULL")[0] == 3
    assert engine.fetch_one("SELECT COUNT(*) FROM exercise_attempts WHERE given_json IS NOT NULL")[0] == 1
    privacy.forget_activity_before(clock.now() - 1)                                         # not old enough
    assert svc.my_work.history(me).total == 2
    privacy.forget_activity_before(clock.now() + 1)
    assert engine.fetch_one("SELECT COUNT(chosen), COUNT(correct) FROM quiz_answers")[0:2] == (0, 3)
    assert engine.fetch_one("SELECT COUNT(given_json), COUNT(correct) FROM exercise_attempts")[0:2] == (0, 1)
    assert svc.my_work.history(me).total == 0


def test_best_scores_follow_the_student_to_any_computer(svc, school, db):  # noqa: F811
    me = abebe(school)
    take_quiz(db, me, [0, 1, 1])
    take_quiz(db, me, [1, 1, 1])
    assert svc.learning.best_scores(me) == {"g7:u1": 67}
    assert svc.learning.best_scores(Learner(school["7A"].id)) == {}


# ------------------------------------------------------------------- HTTP

def test_my_work_over_http(client, admin_token):  # noqa: F811
    h = auth(admin_token)
    year = client.post("/api/school/years", headers=h, json={"ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30"}).json()["id"]
    a = client.post("/api/school/classes", headers=h, json={"academic_year_id": year, "grade": "7", "name": "A"}).json()["id"]
    client.post("/api/school/students/import?commit=true", headers=h, content="roster_no,full_name,class\n1,Abebe,7A\n2,Sara,7A\n".encode())
    client.patch("/api/school", headers=h, json={"student_mode": "signed_in", "guardian_consent_confirmed": True})
    cards = client.post(f"/api/school/classes/{a}/cards", headers=h).json()["cards"]
    me, sara = ({"X-Student-Token": student_session(client, c)} for c in cards)
    abebe_id = next(e["id"] for e in client.get(f"/api/school/classes/{a}/students", headers=h).json()["students"] if e["full_name"] == "Abebe")
    bank = []
    for n in range(3):
        q = client.post("/api/school/question-bank/units/g7-math:u1/questions", headers=h, json={
            "question": f"Which is right for {n}?", "options": ["right", "wrong a", "wrong b", "wrong c"], "answer_index": 0}).json()
        client.post(f"/api/school/question-bank/questions/{q['id']}/review", headers=h, json={"approve": True})
        bank.append(q["id"])
    work = client.post(f"/api/school/classes/{a}/assignments", headers=h, json={
        "kind": "quiz", "unit_id": "g7-math:u1", "due_on": "2020-01-10", "student_ids": [abebe_id]}).json()

    [todo] = client.get("/api/student/my-work", headers=me).json()["todo"]
    assert {"kind": "quiz", "link": f"#work/{work['id']}", "status": "todo", "score": None, "at": None, "from_teacher": True}.items() <= todo.items()
    assert todo["due"]["label_en"] == "Meskerem 10, 2020"
    home = client.get("/api/student/home", headers=me).text
    assert "student_ids" not in home and abebe_id not in home                           # who else has the work is not told

    quiz = client.post("/api/quizzes", headers=me, json={"unit_id": "g7-math:u1"}).json()
    right = [q["options"].index("right") for q in quiz["questions"]]
    chosen = [right[0], (right[1] + 1) % 4, None]
    client.post(f"/api/quizzes/{quiz['quiz_id']}/submit", headers=me, json={"answers": chosen, "assignment_id": work["id"]})
    check = {"unit_id": "g7-math:u1", "section_id": "g7-math:u1:s1.1", "question": "What is 6 × 7?", "answer": "41", "type": "open"}
    client.post("/api/check", headers=me, json=check)
    client.post("/api/check", headers={"X-Class-Id": a}, json=check)                    # not signed in: only the result is kept
    engine = client.app.state.assistant.db.engine
    assert [r[0] is not None for r in engine.fetch_all("SELECT given_json FROM exercise_attempts ORDER BY id")] == [True, False]

    mine = client.get("/api/student/my-work", headers=me).json()
    assert mine["counts"] == {"todo": 0, "overdue": 0, "done": 2} and not mine["more"]
    links = {i["kind"]: i["link"] for i in mine["done"]}
    assert mine["done"][0]["period"] == {"key": "today"}
    path = links["quiz"].replace("#review/", "/api/student/my-work/")
    seen = client.get(path, headers=me).json()
    assert [(q["chosen"], q["right"], q["correct"], q["saved"]) for q in seen["questions"]] == [
        (chosen[0], right[0], True, True), (chosen[1], right[1], False, True), (None, right[2], False, True)]
    assert seen["again"] == f"#work/{work['id']}"
    exercises = client.get(links["exercises"].replace("#review/", "/api/student/my-work/"), headers=me).json()
    assert [(e["exercise"]["question"], e["answer"], e["right_answer"], e["correct"]) for e in exercises["exercises"]] == [
        ("What is 6 × 7?", "41", "42", False)]
    assert client.get("/api/student/my-work/done?only=quiz", headers=me).json()["total"] == 1

    assert client.get(path, headers=sara).status_code == 404                            # another student's attempt
    assert client.get(f"/api/student/my-work/work/{work['id']}", headers=sara).status_code == 404
    assert client.get("/api/student/my-work/exercises/nonsense", headers=me).status_code == 404
    for headers in ({}, {"X-Class-Id": a}):
        refused = client.get("/api/student/my-work", headers=headers)
        assert refused.status_code == 403 and "Sign in" in refused.json()["error"]["message"]
        assert client.get(path, headers=headers).status_code == 403

    client.post("/api/school/contests", headers=h, json={"title": "Exam", "class_ids": [a], "question_ids": bank,
                                                         "duration_minutes": 20, "exam_mode": True, "starts_in_minutes": 0})
    for url in ("/api/student/my-work", "/api/student/my-work/done", path):             # closed while an exam runs
        assert client.get(url, headers=me).status_code == 409
