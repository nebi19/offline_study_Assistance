"""Daily problem and class league: the pick, one answer a day, the streak, the table, and who may do what."""

from datetime import date, timedelta

import pytest

from studyassistant.application.school.contests import ContestInput
from studyassistant.application.school.question_bank import QuestionInput
from studyassistant.application.school.students import Learner, RosterRow
from studyassistant.db import Database
from studyassistant.domain.errors import Conflict, NotFound, PermissionDenied, ValidationFailed
from studyassistant.domain.school.daily_problem import ClassEntry, Tally, day_streak, league, pick

from .test_api import admin_token, auth, client, student_session  # noqa: F401 (fixtures)
from .test_learning import approve_questions, school, svc  # noqa: F401 (fixtures)

DAY = 86400
MONDAY = date(2027, 1, 18)


# ------------------------------------------------------------------ rules

def test_no_question_comes_back_before_the_others_were_used():
    used, order = {}, []
    for n in range(8):
        chosen = pick(["a", "b", "c", "d"], used, f"7:{n}")
        used[chosen] = float(n + 1)
        order.append(chosen)
    assert sorted(order[:4]) == ["a", "b", "c", "d"] and order[4:] == order[:4]
    assert pick(["a", "new"], {"a": 1.0}, "x") == "new"
    assert pick([], {}, "x") is None
    assert len({pick(["a", "b", "c", "d"], {}, f"7:{n}") for n in range(20)}) > 1      # not simply the first one


def test_weekends_and_holidays_do_not_break_the_streak():
    day = lambda n: MONDAY + timedelta(days=n)  # noqa: E731
    school = {day(n) for n in range(-7, 5)}
    assert day_streak({day(-3), day(0)}, school, day(0)) == 2                 # Friday, then Monday
    assert day_streak({day(-3), day(-2), day(0)}, school, day(0)) == 3        # answering on Saturday still counts
    assert day_streak({day(0), day(1)}, school, day(2)) == 2                  # today is not over yet
    assert day_streak({day(0), day(1)}, school, day(3)) == 0                  # missed Wednesday
    assert day_streak({day(0), day(1), day(3)}, school - {day(2)}, day(3)) == 3   # nobody answered: a holiday
    assert day_streak(set(), school, day(0)) == 0


def test_the_league_ranks_by_points_per_student_so_small_classes_can_win():
    big = ClassEntry("a", "7A", 40, Tally(answered=20, right=10, took_part=20))       # 40 points
    small = ClassEntry("b", "7B", 10, Tally(answered=8, right=4, took_part=8))        # 16 points
    same = ClassEntry("c", "7C", 5, Tally(answered=4, right=2, took_part=4))          # 8 points
    rows = league([big, ClassEntry("d", "7D", 0, Tally()), same, small])
    assert [(r.rank, r.entry.label, r.entry.average) for r in rows] == [(1, "7B", 1.6), (1, "7C", 1.6), (3, "7A", 1.0)]


# -------------------------------------------------------------- use cases

def learner(school, who="abebe"):  # noqa: F811
    return Learner(school["7A"].id, school[who].id)


def shown(card, right=True):
    """Where the right (or a wrong) option is on this student's screen."""
    order = card.daily.options_for(card.student_id)
    return order.index(card.daily.problem.answer_index if right else (card.daily.problem.answer_index + 1) % 4)


@pytest.fixture
def daily(svc, school):  # noqa: F811
    approve_questions(svc, school["admin"])
    svc.students.import_roster(school["admin"], [RosterRow(2, "1", "Kebede", "M")], class_id=school["7B"].id, commit=True)
    kebede = svc.students.class_list(school["admin"], school["7B"].id)[1][0].student
    return {**school, "kebede": kebede}


def test_without_approved_questions_there_is_no_problem(svc, school):  # noqa: F811
    assert svc.daily_problem.for_learner(learner(school)) is None
    (grade,) = svc.daily_problem.board(school["admin"]).grades
    assert (grade.grade, grade.available, grade.today) == ("7", 0, None)


def test_the_same_problem_all_day_for_the_whole_grade_even_if_the_bank_changes(svc, daily, clock):
    first = svc.daily_problem.for_learner(learner(daily)).daily
    b = svc.daily_problem.for_learner(Learner(daily["7B"].id, daily["kebede"].id)).daily
    assert b == first
    svc.question_bank.review(daily["admin"], first.problem.question_id, False)
    assert svc.daily_problem.for_learner(learner(daily)).daily == first
    clock.t += DAY
    second = svc.daily_problem.for_learner(learner(daily)).daily
    assert second.id != first.id and second.problem.question_id != first.problem.question_id


def test_hidden_units_are_left_out(svc, daily, engine):
    Database(engine).set_unit_hidden("g7:u1", True)
    assert svc.daily_problem.for_learner(learner(daily)) is None


def test_one_answer_and_the_result_at_once(svc, daily):
    me = learner(daily)
    card = svc.daily_problem.for_learner(me)
    assert card.answer is None and card.streak == 0
    card = svc.daily_problem.answer(me, card.daily.id, shown(card))
    assert card.answer.correct and card.streak == 1
    with pytest.raises(Conflict, match="already"):
        svc.daily_problem.answer(me, card.daily.id, shown(card, right=False))
    assert svc.daily_problem.for_learner(me).answer.correct
    with pytest.raises(ValidationFailed):
        svc.daily_problem.answer(learner(daily, "sara"), card.daily.id, 7)
    with pytest.raises(PermissionDenied):
        svc.daily_problem.answer(Learner(daily["7A"].id), card.daily.id, 0)         # a class, but nobody signed in
    assert svc.daily_problem.for_learner(Learner(daily["7A"].id)) is None


def test_the_table_itself_refuses_a_second_answer(svc, daily, engine):
    card = svc.daily_problem.for_learner(learner(daily))
    svc.daily_problem.answer(learner(daily), card.daily.id, 0)
    with pytest.raises(Exception, match="UNIQUE"):
        engine.execute("INSERT INTO daily_answers VALUES (?, ?, 0, 1, 0)", (card.daily.id, card.student_id))


def test_yesterdays_problem_is_refused_after_midnight(svc, daily, clock):
    old = svc.daily_problem.for_learner(learner(daily))
    clock.t += DAY
    with pytest.raises(Conflict, match="closed"):
        svc.daily_problem.answer(learner(daily), old.daily.id, 0)
    assert svc.daily_problem.for_learner(learner(daily)).answer is None


def test_the_league_counts_the_week_and_the_term(svc, daily, clock):
    clock.t += (7 - clock.today().weekday()) % 7 * DAY                       # a Monday
    for who, right in (("abebe", True), ("sara", False)):
        card = svc.daily_problem.for_learner(learner(daily, who))
        svc.daily_problem.answer(learner(daily, who), card.daily.id, shown(card, right))
    rows = svc.daily_problem.for_learner(learner(daily)).leagues.week
    assert [(r.rank, r.entry.label, r.entry.average, r.entry.tally.took_part) for r in rows] == [
        (1, "7A", 2.0, 2), (2, "7B", 0.0, 0)]
    clock.t += 7 * DAY
    leagues = svc.daily_problem.for_learner(learner(daily)).leagues
    assert [r.entry.average for r in leagues.week] == [0.0, 0.0]              # a new week starts at nothing
    assert [r.entry.average for r in leagues.term] == [2.0, 0.0]


def test_a_group_member_answers_for_their_school_class(svc, daily, clock):
    admin, teacher = daily["admin"], daily["teacher"]
    svc.academic.update_school(admin, {"tutoring_allowed": True})
    group = svc.tutoring.create(teacher, "Saturday maths", "7")
    svc.tutoring.ctx.students.add_member(group.id, daily["abebe"].id, clock.now())
    card = svc.daily_problem.for_learner(Learner(group.id, daily["abebe"].id))
    assert card.class_id == daily["7A"].id
    svc.daily_problem.answer(Learner(group.id, daily["abebe"].id), card.daily.id, 0)
    assert {r.entry.label: r.entry.tally.answered for r in svc.daily_problem.for_learner(learner(daily)).leagues.week} == {
        "7A": 1, "7B": 0}


def test_a_teacher_may_replace_the_problem_only_before_the_first_answer(svc, daily):
    teacher = daily["teacher"]
    seen = []
    for _ in range(3):                                                        # goes round all the questions
        today = svc.daily_problem.board(teacher).grades[0].today
        seen.append(today.problem.question_id)
        svc.daily_problem.replace_today(teacher, today.id)
    assert len(set(seen)) == 3
    with pytest.raises(NotFound):
        svc.daily_problem.replace_today(teacher, today.id)                    # replaced a moment ago
    card = svc.daily_problem.for_learner(learner(daily))
    assert svc.daily_problem.board(teacher).grades[0].replaceable
    svc.daily_problem.answer(learner(daily), card.daily.id, 0)
    assert not svc.daily_problem.board(teacher).grades[0].replaceable
    with pytest.raises(Conflict, match="already answered"):
        svc.daily_problem.replace_today(teacher, card.daily.id)
    other = svc.staff.create(daily["admin"], "Hana Girma", "hana", "temporary1", ["teacher"])
    assert svc.daily_problem.board(other).grades == []                        # teaches no class yet
    with pytest.raises(NotFound):
        svc.daily_problem.replace_today(other, card.daily.id)


def test_a_single_question_cannot_be_replaced(svc, school):  # noqa: F811
    q = svc.question_bank.add(school["admin"], "g7:u1", QuestionInput("What is 2 + 2?", ["4", "5", "6", "7"], 0))
    svc.question_bank.review(school["admin"], q.id, True)
    (grade,) = svc.daily_problem.board(school["admin"]).grades
    assert not grade.replaceable
    with pytest.raises(ValidationFailed, match="no other"):
        svc.daily_problem.replace_today(school["admin"], grade.today.id)


def test_a_teacher_sees_counts_for_their_own_classes_only(svc, daily, clock):
    kebede = Learner(daily["7B"].id, daily["kebede"].id)
    card = svc.daily_problem.for_learner(kebede)
    svc.daily_problem.answer(kebede, card.daily.id, shown(card))
    (mine,), (everything,) = svc.daily_problem.board(daily["teacher"]).grades, svc.daily_problem.board(daily["admin"]).grades
    assert (mine.mine.answered, mine.students) == (0, 2)
    assert (everything.mine.answered, everything.mine.right, everything.students) == (1, 1, 3)
    assert [r.entry.label for r in mine.leagues.week] == ["7B", "7A"]         # the league is for everyone
    clock.t += DAY
    (tomorrow,) = svc.daily_problem.board(daily["admin"]).grades
    assert [(d.daily.id, d.mine.answered) for d in tomorrow.recent] == [(card.daily.id, 1)]


def test_only_the_admin_switches_it_off_for_the_school(svc, daily):
    card = svc.daily_problem.for_learner(learner(daily))
    with pytest.raises(PermissionDenied):
        svc.daily_problem.set_on(daily["teacher"], False)
    svc.daily_problem.set_on(daily["admin"], False)
    assert svc.daily_problem.for_learner(learner(daily)) is None
    assert not svc.daily_problem.board(daily["teacher"]).on
    with pytest.raises(Conflict):
        svc.daily_problem.answer(learner(daily), card.daily.id, 0)
    svc.daily_problem.set_on(daily["admin"], True)
    assert svc.daily_problem.for_learner(learner(daily)).daily == card.daily


def test_deleting_a_student_or_old_activity_removes_the_answers(svc, daily, engine, clock):
    for who in ("abebe", "sara"):
        card = svc.daily_problem.for_learner(learner(daily, who))
        svc.daily_problem.answer(learner(daily, who), card.daily.id, 0)
    svc.system.delete_student(daily["admin"], daily["abebe"].id)
    assert [r[0] for r in engine.fetch_all("SELECT student_id FROM daily_answers")] == [daily["sara"].id]
    svc.system.ctx.privacy.forget_activity_before(clock.now() + 1)
    assert engine.fetch_all("SELECT * FROM daily_answers") == []


# ------------------------------------------------------------------- HTTP

def test_the_daily_problem_over_http(client, admin_token):  # noqa: F811
    h = auth(admin_token)
    year = client.post("/api/school/years", headers=h, json={
        "ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30"}).json()["id"]
    c = client.post("/api/school/classes", headers=h, json={"academic_year_id": year, "grade": "7", "name": "A"}).json()["id"]
    client.patch("/api/school", headers=h, json={"student_mode": "signed_in", "guardian_consent_confirmed": True})
    client.post("/api/school/students/import?commit=true", headers=h, content="roster_no,full_name,class\n1,Abebe Kebede,7A\n".encode())
    card = client.post(f"/api/school/classes/{c}/cards", headers=h, json={}).json()["cards"][0]
    unit = next(u["id"] for u in client.get("/api/school/question-bank/units", headers=h).json()["units"] if u["grade"] == "7")
    q = client.post(f"/api/school/question-bank/units/{unit}/questions", headers=h, json={
        "question": "What is 6 x 7?", "options": ["42", "36", "48", "49"], "answer_index": 0, "explanation": "6 x 7 = 42"}).json()
    client.post(f"/api/school/question-bank/questions/{q['id']}/review", headers=h, json={"approve": True})

    assert client.get("/api/student/league").json() == {"problem": None}
    me = {"X-Student-Token": student_session(client, card)}
    problem = client.get("/api/student/league", headers=me).json()["problem"]
    assert problem["result"] is None and "right" not in problem and "explanation" not in problem
    right = problem["options"].index("42")
    body = {"problem_id": problem["id"], "choice": right}
    result = client.post("/api/student/league/answer", headers=me, json=body).json()["problem"]["result"]
    assert result == {"choice": right, "correct": True, "right": right, "explanation": "6 x 7 = 42", "points": 3}
    assert client.post("/api/student/league/answer", headers=me, json=body).status_code == 409

    board = client.get("/api/school/league", headers=h).json()
    today = board["grades"][0]["today"]
    assert (today["answered"], today["replaceable"], board["grades"][0]["league"]["week"][0]["average"]) == (1, False, 3.0)
    assert client.get("/api/school/league").status_code == 401
    assert client.put("/api/school/league/switch", headers=h, json={"on": False}).json()["grades"] == []


def test_it_is_closed_while_an_exam_runs(client, admin_token):  # noqa: F811
    s = client.app.state.school
    staff = s.auth.authenticate(admin_token)
    s.academic.create_year(staff, 2019, date(2026, 9, 11), date(2027, 7, 7))
    c = s.academic.create_class(staff, s.academic.current_year().id, "7", "A")
    unit = next(u.id for u in s.question_bank.ctx.catalog.units() if u.grade == "7")
    ids = []
    for n in range(3):
        q = s.question_bank.add(staff, unit, QuestionInput(f"What is {n} + {n}?", [str(2 * n + k) for k in range(4)], 0))
        ids.append(s.question_bank.review(staff, q.id, True).id)
    s.contests.create(staff, ContestInput("Friday exam", [c.id], ids, s.contests.now(), 30, True))
    assert client.get("/api/student/league", headers={"X-Class-Id": c.id}).status_code == 409
    assert client.post("/api/student/league/answer", headers={"X-Class-Id": c.id},
                       json={"problem_id": "x", "choice": 0}).status_code == 409


def test_a_problem_of_a_coming_contest_is_not_given_away(svc, daily, clock):
    ids = [q.id for q in svc.question_bank.questions(daily["admin"], "g7:u1")[1]]
    contest = ContestInput("Friday exam", [daily["7A"].id], ids[:3], clock.now() + 2 * DAY, 20, True)
    svc.contests.create(daily["teacher"], contest)
    assert svc.daily_problem.for_learner(learner(daily)) is None              # all three are in it
    clock.t += 3 * DAY
    assert svc.daily_problem.for_learner(learner(daily)).daily.problem.question_id in ids
