"""A student's own progress: marks only once locked, own attendance and topics, and news since the last visit."""

import json

import pytest

from studyassistant.application.school.contests import ContestInput
from studyassistant.application.school.gradebook import ComponentInput
from studyassistant.application.school.learning import AssignmentInput
from studyassistant.application.school.question_bank import QuestionInput
from studyassistant.application.school.students import Learner
from studyassistant.db import Database
from studyassistant.domain.errors import PermissionDenied
from studyassistant.domain.school.mastery import Level
from studyassistant.domain.school.my_progress import (
    FIRST_LOOK_BACK,
    VISIT_GAP,
    News,
    NewsKind,
    Standing,
    Topic,
    Visit,
    one_line_per_kind,
    open_page,
)

from .test_api import admin_token, auth, client  # noqa: F401 (fixtures)
from .test_class_questions import web  # noqa: F401 (fixture)
from .test_gradebook import PLAN, book, enter  # noqa: F401 (fixture)
from .test_learning import SETS, school, svc  # noqa: F401 (fixtures)

DAY = 86400


# ------------------------------------------------------------------- rules

def test_a_visit_goes_on_while_the_student_keeps_coming_back():
    first = open_page(None, 1_000_000)
    assert first == Visit(1_000_000 - FIRST_LOOK_BACK, 1_000_000)
    again = open_page(first, 1_000_000 + VISIT_GAP)                    # still the same visit: the news stays
    assert again == Visit(first.news_since, 1_000_000 + VISIT_GAP)
    later = open_page(again, again.opened_at + VISIT_GAP + 1)           # from the last look on, so nothing is lost
    assert later.news_since == again.opened_at


def test_news_is_one_line_per_kind_with_the_newest_first_named():
    lines = one_line_per_kind([News(NewsKind.WORK, 1, "Old"), News(NewsKind.WORK, 3, "New"), News(NewsKind.WORK, 2, "Middle"),
                               News(NewsKind.MARKS, 1, "Mathematics")])
    assert [(n.kind, n.title, n.count) for n in lines] == [("marks", "Mathematics", 1), ("work", "New", 3)]


def test_every_level_has_an_encouraging_word():
    standings = {level: Topic(SETS, level).standing for level in Level}
    assert standings[Level.MASTERED] == Standing.STRONG
    assert standings[Level.PRACTISING] == standings[Level.STARTED] == Standing.GROWING
    assert standings[Level.STRUGGLING] == standings[Level.NOT_STARTED] == Standing.START


# ------------------------------------------------------------------- marks

@pytest.fixture
def sara(school):  # noqa: F811
    return Learner(school["7A"].id, school["sara"].id)


@pytest.fixture
def abebe(school):  # noqa: F811
    return Learner(school["7A"].id, school["abebe"].id)


def news(svc, learner):  # noqa: F811
    return [(n.kind, n.title, n.count) for n in svc.my_progress.open_home(learner).news]


def test_marks_are_shown_only_when_the_sheet_is_locked(svc, book, sara, abebe):  # noqa: F811
    enter(svc, book, [("sara", "Mid test", "40"), ("sara", "Final", "80"), ("sara", "Quizzes", "5"), ("abebe", "Final", "50")])
    for status in ("open", "submitted"):
        svc.gradebook.set_status(book["teacher"], *book["key"], status)
        [term] = svc.my_progress.mine(sara).marks
        assert [(s.subject.name_en, s.tests, s.total) for s in term.subjects] == [("Mathematics", None, None)]
        assert news(svc, sara) == []
    svc.gradebook.set_status(book["admin"], *book["key"], "locked")

    [term] = svc.my_progress.mine(sara).marks
    [maths] = term.subjects
    assert [(t.name, t.score, t.max_mark) for t in maths.tests] == [("Quizzes", 5, 10), ("Mid test", 40, 50), ("Final", 80, 100)]
    assert maths.total == 10 + 24 + 40
    [maths] = svc.my_progress.mine(abebe).marks[0].subjects             # tests without a mark: no total yet
    assert [t.score for t in maths.tests] == [None, None, 50] and maths.total is None
    assert news(svc, sara) == [("marks", "Mathematics", 1)]

    svc.gradebook.set_status(book["admin"], *book["key"], "open")       # reopened: gone again
    assert svc.my_progress.mine(sara).marks[0].subjects[0].tests is None
    assert news(svc, sara) == []


def test_only_a_signed_in_student_has_progress(svc, school):  # noqa: F811
    for nobody in (None, Learner(school["7A"].id)):
        with pytest.raises(PermissionDenied):
            svc.my_progress.mine(nobody)
        with pytest.raises(PermissionDenied):
            svc.my_progress.open_home(nobody)


def test_marks_and_attendance_stay_those_of_the_school_class_in_a_tutoring_group(svc, book, sara, clock):  # noqa: F811
    svc.gradebook.set_status(book["admin"], *book["key"], "locked")
    svc.attendance.save(book["teacher"], book["7A"].id, clock.today(), {sara.student_id: ("late", "")})
    svc.academic.update_school(book["admin"], {"tutoring_allowed": True})
    group = svc.tutoring.create(book["teacher"], "Saturday maths", "7")
    svc.my_progress.ctx.students.add_member(group.id, sara.student_id, clock.now())
    mine = svc.my_progress.mine(Learner(group.id, sara.student_id))
    assert mine.marks[0].subjects[0].tests is not None and len(mine.attendance.marks) == 1


# -------------------------------------------------------------- attendance

def test_attendance_is_the_students_own_days(svc, school, sara, abebe, clock):  # noqa: F811
    teacher, a = school["teacher"], school["7A"]
    first = clock.today()
    for mark in ("absent", "excused", "late"):
        svc.attendance.save(teacher, a.id, clock.today(), {sara.student_id: (mark, "private words")})
        clock.t += DAY * (2 if clock.today().weekday() == 5 else 1)
    mine = svc.my_progress.mine(sara).attendance
    assert [str(m) for _, m in mine.marks] == ["absent", "excused", "late"]
    assert [excused for _, excused in mine.missed] == [True, False] and mine.missed[1][0] == first
    assert svc.my_progress.mine(abebe).attendance.missed == []


# ------------------------------------------------------------------ topics

def standing(svc, learner):  # noqa: F811
    return {t.unit.id: t.standing for t in svc.my_progress.mine(learner).topics}


def set_contest(svc, school, clock):  # noqa: F811
    ids = []
    for n in range(5):
        q = svc.question_bank.add(school["admin"], "g7:u1", QuestionInput(f"What is {n} + {n}?", [str(2 * n + k) for k in range(4)], 0))
        svc.question_bank.review(school["admin"], q.id, True)
        ids.append(q.id)
    return svc.contests.create(school["teacher"], ContestInput("Friday contest", [school["7A"].id], ids, clock.now(), 20, False))


def answer_all(svc, learner, contest):  # noqa: F811
    view = svc.contests.view(learner, contest.id)
    for no, problem in enumerate(contest.problems):
        svc.contests.answer(learner, contest.id, no, view.options(no).index(problem.answer_index))


def test_a_running_contest_does_not_show_in_the_topics(svc, school, sara, abebe, clock):  # noqa: F811
    contest = set_contest(svc, school, clock)
    answer_all(svc, sara, contest)
    assert standing(svc, sara) == {"g7:u1": "start", "g7:u2": "start"}   # nothing told about the answers yet
    clock.t += 20 * 60
    assert standing(svc, sara) == {"g7:u1": "strong", "g7:u2": "start"}
    assert svc.my_progress.open_home(sara).strong == 1
    assert standing(svc, abebe)["g7:u1"] == "start"                      # somebody else's answers


def test_topics_follow_the_units_the_class_can_open(svc, school, sara, engine):  # noqa: F811
    db = Database(engine)
    db.save_quiz("q1", "g7:u2", "en", [])
    db.log_attempt("q1", 2, 3, class_section_id=school["7A"].id, student_id=sara.student_id)
    assert standing(svc, sara)["g7:u2"] == "growing"
    svc.learning.set_unit_hidden(school["teacher"], school["7A"].id, "g7:u2", True)
    assert list(standing(svc, sara)) == ["g7:u1"]


# -------------------------------------------------------------------- news

def test_news_stays_for_the_visit_and_is_gone_at_the_next(svc, school, sara, abebe, clock):  # noqa: F811
    teacher, a = school["teacher"], school["7A"]
    assert news(svc, sara) == []
    clock.t += DAY
    work = AssignmentInput("section", "g7:u1", title="Read about sets", section_id="g7:u1:s1.1")
    svc.learning.create_assignment(teacher, a.id, work)
    clock.t += 1
    svc.learning.create_assignment(teacher, a.id, AssignmentInput(
        "section", "g7:u2", title="For Abebe", section_id="g7:u2:s2.1", student_ids=(abebe.student_id,)))
    question = svc.class_questions.ask(sara, "g7:u1", None, "What is an empty set?")
    svc.class_questions.answer(teacher, [question.id], "A set with nothing in it", False)
    clock.t += 60
    expected = [("answer", "", 1), ("work", "Read about sets", 1)]
    assert news(svc, sara) == expected
    clock.t += 600
    assert news(svc, sara) == expected                                  # back on Home during the same visit
    assert news(svc, abebe) == [("work", "For Abebe", 2)]                # not Sara's answer
    clock.t += DAY
    assert news(svc, sara) == []


def test_work_already_done_is_not_news(svc, school, sara, clock):  # noqa: F811
    svc.learning.create_assignment(school["teacher"], school["7A"].id,
                                   AssignmentInput("section", "g7:u1", title="Read about sets", section_id="g7:u1:s1.1"))
    clock.t += 1
    [line] = svc.my_progress.open_home(sara).news
    assert line.link == "#unit/g7%3Au1/lessons/g7%3Au1%3As1.1"
    svc.learning.complete_section(sara, "g7:u1:s1.1")
    assert news(svc, sara) == []


def test_a_contest_is_news_when_it_is_set_and_when_its_results_are_ready(svc, school, sara, abebe, clock):  # noqa: F811
    contest = set_contest(svc, school, clock)
    clock.t += 1
    assert news(svc, sara) == news(svc, abebe) == [("contest", "Friday contest", 1)]
    answer_all(svc, sara, contest)
    clock.t += DAY
    assert news(svc, sara) == [("results", "Friday contest", 1)]
    assert news(svc, abebe) == []                                       # did not take part


# --------------------------------------------------------------- over HTTP

def test_my_progress_over_http(client, web):  # noqa: F811
    h, a, abebe, sara = web["h"], web["a"], web["abebe"], web["sara"]
    for who in ({}, {"X-Class-Id": a}, h):
        assert client.get("/api/student/my-progress", headers=who).status_code == 403
        assert client.post("/api/student/my-progress/visit", headers=who).status_code == 403

    students = client.get(f"/api/school/classes/{a}/students", headers=h).json()["students"]
    ids = {s["full_name"]: s["id"] for s in students}
    app = client.app.state.school
    admin = app.auth.authenticate(h["Authorization"].removeprefix("Bearer "))
    subject, term = app.academic.create_subject(admin, "MATH", "Mathematics", "ሒሳብ"), app.academic.current_year().terms[0]
    app.staff.assign(admin, admin.id, a, subject.id)
    plan = app.gradebook.set_plan(admin, subject.id, "7", term.id, [ComponentInput(c.name, c.weight, c.max_mark) for c in PLAN])
    app.gradebook.ctx.gradebook.set_mark(plan[2].id, ids["Abebe Kebede"], 91, "manual", admin.id, 1.0)
    app.gradebook.ctx.gradebook.set_mark(plan[2].id, ids["Sara Ali"], 47, "manual", admin.id, 1.0)
    waiting = client.get("/api/student/my-progress", headers=sara)
    assert waiting.headers["cache-control"] == "no-store" and "47" not in waiting.text and "Final" not in waiting.text
    app.gradebook.set_status(admin, a, subject.id, term.id, "locked")

    body = client.get("/api/student/my-progress", headers=sara).json()
    [maths] = body["marks"][0]["subjects"]
    assert maths["finished"] and maths["tests"][2] == {"name": "Final", "score": 47, "max": 100} and maths["total"] is None
    told = json.dumps(body)
    assert "91" not in told and "Abebe" not in told and "rank" not in told and "average" not in told

    home = client.post("/api/student/my-progress/visit", headers=sara).json()
    assert home["news"] == [{"kind": "marks", "title": "Mathematics", "title_am": "ሒሳብ",
                             "count": 1, "link": "#progress"}]
    assert home["strong"] == 0 and home["units"] > 0 and home["exam"] is None


def test_closed_while_an_exam_runs(client, web):  # noqa: F811
    h, ids = web["h"], []
    for n in range(3):
        q = client.post("/api/school/question-bank/units/g7-math:u1/questions", headers=h, json={
            "question": f"What is {n} + {n}?", "options": [str(2 * n + k) for k in range(4)], "answer_index": 0}).json()
        client.post(f"/api/school/question-bank/questions/{q['id']}/review", headers=h, json={"approve": True})
        ids.append(q["id"])
    made = client.post("/api/school/contests", headers=h, json={
        "title": "Unit 1 test", "class_ids": [web["a"]], "question_ids": ids, "duration_minutes": 20, "starts_in_minutes": 0,
        "exam_mode": True})
    assert made.status_code == 201, made.text
    assert client.get("/api/student/my-progress", headers=web["sara"]).status_code == 409
    assert client.post("/api/student/my-progress/visit", headers=web["sara"]).status_code == 409
