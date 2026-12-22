"""Streaks and badges: the rules, the service on real data, and the routes."""

from datetime import date, datetime, timedelta

import pytest

from studyassistant.application.school.students import Learner
from studyassistant.domain.errors import PermissionDenied
from studyassistant.domain.school.awards import BadgeKind, QuizScore, badges, streak, week_of

from .test_api import admin_token, auth, client  # noqa: F401 (fixtures)
from .test_learning import INTEGERS, SETS, school, svc  # noqa: F401 (fixtures)

MON = date(2026, 11, 2)  # a Monday


def days(*weeks_ago: int, per_week: int = 5, today: date = MON + timedelta(days=16)) -> dict[date, int]:
    return {week_of(today) - timedelta(weeks=w) + timedelta(days=1): per_week for w in weeks_ago}


# ------------------------------------------------------------------ the rules


def test_a_streak_counts_weeks_in_a_row_and_this_week_cannot_break_it():
    today = MON + timedelta(days=16)                 # Wednesday, week 3
    school = days(0, 1, 2, 3, 4)
    assert streak(days(1, 2, 3), school, today, 5).weeks == 3          # nothing yet this week: still 3
    s = streak(days(0, 1, 2, 3), school, today, 5)
    assert (s.weeks, s.this_week) == (4, True)
    assert streak(days(0, 1, 3, 4), school, today, 5).weeks == 2       # week 2 was missed
    assert streak(days(1, 2, per_week=4), school, today, 5).weeks == 0  # not enough practice


def test_holidays_do_not_break_a_streak():
    today = MON + timedelta(days=30)
    school = days(0, 1, 4, 5, today=today)            # weeks 2 and 3: nobody at the school practised
    s = streak(days(0, 1, 4, 5, today=today), school, today, 5)
    assert s.weeks == 4
    assert s.recent[-6:] == ("done", "done", "closed", "closed", "done", "done")


def test_badges_come_from_quizzes_lessons_and_exercises():
    quizzes = [QuizScore("g7:u1", 3, 5, 10.0), QuizScore("g7:u1", 4, 5, 20.0), QuizScore("g7:u1", 5, 5, 30.0),
               QuizScore("g7:u2", 2, 2, 40.0)]                         # too short to count
    sections = {"g7:u1:s1.1": 50.0, "g7:u1:s1.2": 60.0, "g7:u2:s2.1": 70.0}
    got = badges([SETS, INTEGERS], quizzes, sections, [float(n) for n in range(100, 127)])
    assert [(b.kind, b.unit.id if b.unit else b.count, b.earned_at) for b in got] == [
        (BadgeKind.SOLVER, 25, 124.0), (BadgeKind.SOLVER, 10, 109.0),
        (BadgeKind.READER, "g7:u2", 70.0), (BadgeKind.READER, "g7:u1", 60.0),
        (BadgeKind.MASTER, "g7:u1", 20.0),                             # the first quiz with 80%
    ]
    assert badges([SETS], [], {"g7:u1:s1.1": 1.0}, []) == []             # half the unit read


# ----------------------------------------------------------------- real data


def practise(engine, at: datetime, class_id: str, student_id: str | None, unit: str = "g7:u1", score: int = 4, total: int = 5,
             right: int = 0) -> None:
    ts = at.timestamp()
    engine.execute("INSERT OR IGNORE INTO quizzes (id, created_at, unit_id, language, questions_json) VALUES ('q', 0, ?, 'en', '[]')",
                   (unit,))
    engine.execute("""INSERT INTO quiz_attempts (quiz_id, submitted_at, score, total, class_section_id, student_id)
                      VALUES ('q', ?, ?, ?, ?, ?)""", (ts, score, total, class_id, student_id))
    for n in range(right):
        engine.execute("""INSERT INTO exercise_attempts (checked_at, unit_id, class_section_id, student_id, correct, exercise_key)
                          VALUES (?, ?, ?, ?, 1, ?)""", (ts, unit, class_id, student_id, f"{student_id}-{ts}-{n}"))


def test_students_and_teachers_see_streaks_and_badges(svc, school, engine, clock):
    a, b, abebe, sara = school["7A"], school["7B"], school["abebe"], school["sara"]
    today = datetime.fromtimestamp(clock.now())
    for weeks_ago in (0, 1, 2):
        for _ in range(5):
            practise(engine, today - timedelta(weeks=weeks_ago), a.id, None)   # anonymous class practice
    practise(engine, today - timedelta(weeks=1), a.id, sara.id, right=12)
    practise(engine, today, a.id, sara.id)
    for _ in range(5):
        practise(engine, today, b.id, None)

    mine = svc.awards.for_learner(Learner(a.id, sara.id))
    assert mine.class_streak.weeks == 3 and mine.streak.weeks == 2
    assert {bd.key for bd in mine.badges} == {"master:g7:u1", "solver:10"}
    assert svc.awards.for_learner(Learner(b.id)).class_streak.weeks == 1
    assert svc.awards.for_learner(Learner(a.id)).streak is None          # no name, no badges

    with pytest.raises(PermissionDenied):
        svc.awards.for_class(school["teacher"], b.id)                     # not their class
    report = svc.awards.for_class(school["teacher"], a.id)
    rows = {r.enrolled.student.full_name: r for r in report.students}
    assert report.streak.weeks == 3 and not report.signed_in
    assert len(rows["Sara"].badges) == 2 and rows["Abebe"].badges == () and rows["Abebe"].streak.weeks == 0
    assert abebe.id in {r.enrolled.student.id for r in report.students}


def test_awards_over_http(client, admin_token):  # noqa: F811
    h = auth(admin_token)
    year = client.post("/api/school/years", headers=h, json={
        "ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30", "make_current": True}).json()
    a = client.post("/api/school/classes", headers=h, json={"academic_year_id": year["id"], "grade": "7", "name": "A"}).json()
    report = client.get(f"/api/school/classes/{a['id']}/awards", headers=h).json()
    assert report["streak"] == {"weeks": 0, "this_week": False, "recent": ["closed"] * 7 + ["missed"]} and report["students"] == []
    assert client.get(f"/api/school/classes/{a['id']}/awards").status_code == 401
    mine = client.get("/api/student/awards", headers={"X-Class-Id": a["id"]}).json()
    assert mine["class"]["label"] == a["label"] and mine["class_streak"]["weeks"] == 0 and mine["streak"] is None
    assert client.get("/api/student/awards").json()["class"] is None
