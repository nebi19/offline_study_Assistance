"""Grade 8 exam readiness: the verdict, evidence from every class a student was in, and mock exams."""

import pytest

from studyassistant.application.school.question_bank import QuestionInput
from studyassistant.application.school.readiness import MockInput
from studyassistant.application.school.students import Learner
from studyassistant.db import Database
from studyassistant.domain.errors import PermissionDenied, ValidationFailed
from studyassistant.domain.school.mastery import Evidence
from studyassistant.domain.school.readiness import MockResult, Readiness, UnitEvidence, Verdict

from .test_api import admin_token, auth, client  # noqa: F401 (fixtures)
from .test_learning import school, svc  # noqa: F401 (fixtures)


def unit(uid, right, answered):
    return UnitEvidence(uid, Evidence(quiz_right=right, quiz_total=answered))


def test_the_verdict_needs_enough_units_practised_and_each_unit_counts_the_same():
    assert Readiness((unit("u1", 0, 0), unit("u2", 0, 0))).verdict == Verdict.TOO_LITTLE
    # one unit done perfectly is not enough to tell
    assert Readiness((unit("u1", 10, 10), unit("u2", 0, 0), unit("u3", 0, 0))).verdict == Verdict.TOO_LITTLE
    r = Readiness((unit("u1", 10, 10), unit("u2", 1, 5), unit("u3", 0, 0)))
    assert round(r.coverage, 2) == 0.67 and r.score == pytest.approx(0.6) and r.verdict == Verdict.ALMOST
    assert r.to_work_on() == ["u2", "u3"]                                  # weakest first, then untouched
    assert Readiness((unit("u1", 9, 10), unit("u2", 4, 5))).verdict == Verdict.READY
    assert Readiness((unit("u1", 1, 10), unit("u2", 2, 5))).verdict == Verdict.NOT_YET
    assert MockResult("m", "Mock", 0, 7, 10).percent == 70


@pytest.fixture
def grade8(svc, school):  # noqa: F811
    admin, teacher = school["admin"], school["teacher"]
    c = svc.academic.create_class(admin, school["7A"].academic_year_id, "8", "A")
    svc.staff.assign(admin, teacher.id, c.id, svc.academic.subjects()[0].id)
    return {**school, "8A": c}


def test_readiness_counts_work_done_in_last_years_class(svc, grade8, engine):
    db, a = Database(engine), grade8["7A"].id
    abebe = grade8["abebe"].id
    db.save_quiz("q1", "g7:u1", "en", [])
    db.log_attempt("q1", 5, 5, class_section_id=a, student_id=abebe)          # in Grade 7
    for n in range(4):
        db.log_exercise("g8:u1", n < 2, class_section_id=a, student_id=abebe, section_id=None, exercise_key=f"k{n}")
    svc.students.transfer(grade8["admin"], abebe, grade8["8A"].id)          # now in Grade 8

    report = svc.readiness.for_class(grade8["admin"], grade8["8A"].id)
    assert [u.id for u in report.units] == ["g7:u1", "g7:u2", "g8:u1"]
    (enrolled, r), = report.rows
    assert enrolled.student.id == abebe
    assert [u.evidence.answered for u in r.units] == [5, 0, 4]
    assert r.verdict == Verdict.READY and r.score == pytest.approx((1 + 0.5) / 2)
    assert r.to_work_on() == ["g8:u1", "g7:u2"]

    mine = svc.readiness.for_learner(Learner(grade8["8A"].id, abebe))
    assert mine.readiness.verdict == Verdict.READY
    assert svc.readiness.for_learner(Learner(a, grade8["sara"].id)) is None   # Grade 7: not yet
    with pytest.raises(ValidationFailed, match="Grade 8"):
        svc.readiness.for_class(grade8["admin"], a)


def test_the_school_sets_the_exam_date_and_everyone_sees_the_days_left(svc, grade8, clock):
    with pytest.raises(PermissionDenied):
        svc.readiness.set_exam_date(grade8["teacher"], "2019-10-01")
    with pytest.raises(ValidationFailed):
        svc.readiness.set_exam_date(grade8["admin"], "soon")
    exam = svc.readiness.set_exam_date(grade8["admin"], "2099-10-01")
    assert exam.ec == "2099-10-01" and exam.days_left > 0
    assert svc.readiness.set_exam_date(grade8["admin"], None) is None


def test_a_mock_exam_takes_questions_from_every_exam_unit(svc, grade8, clock):
    admin = grade8["admin"]
    for uid in ("g7:u1", "g7:u2", "g8:u1"):
        for n in range(5):
            q = svc.question_bank.add(admin, uid, QuestionInput(f"{uid}: what is {n} + {n}?", [str(2 * n + k) for k in range(4)], 0))
            svc.question_bank.review(admin, q.id, True)

    def mock(count, classes=None):
        return MockInput("Mock exam 1", classes or [grade8["8A"].id], count, clock.now() + 600, 60)

    with pytest.raises(ValidationFailed, match="only 15"):
        svc.readiness.create_mock(admin, mock(20))
    with pytest.raises(ValidationFailed, match="Grade 8"):
        svc.readiness.create_mock(admin, mock(10, [grade8["7A"].id]))
    c = svc.readiness.create_mock(admin, mock(10))
    assert c.kind == "mock" and c.exam_mode and len(c.problems) == 10
    per_unit = {uid: sum(1 for p in c.problems if p.unit_id == uid) for uid in ("g7:u1", "g7:u2", "g8:u1")}
    assert sorted(per_unit.values()) == [3, 3, 4]                         # spread evenly
    assert svc.contests.board(admin, c.id).contest.kind == "mock"          # stored and read back
    assert [m.id for m in svc.readiness.for_class(admin, grade8["8A"].id).mocks] == [c.id]


def test_readiness_over_http(client, admin_token):  # noqa: F811
    h = auth(admin_token)
    year = client.post("/api/school/years", headers=h, json={
        "ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30"}).json()["id"]
    c = client.post("/api/school/classes", headers=h, json={"academic_year_id": year, "grade": "8", "name": "A"}).json()["id"]
    client.post("/api/school/students/import?commit=true", headers=h, content="roster_no,full_name,class\n1,Abebe Kebede,8A\n".encode())
    assert client.put("/api/school/readiness/exam-date", headers=h, json={"date": "2019-10-20"}).status_code == 200
    body = client.get("/api/school/readiness", headers=h).json()
    assert body["exam"]["date"] == "2019-10-20" and body["units"] and body["questions"] == 0
    res = client.get(f"/api/school/readiness/classes/{c}", headers=h)
    assert res.status_code == 200, res.text
    row = res.json()["students"][0]
    assert row["full_name"] == "Abebe Kebede" and row["verdict"] == "too_little" and row["score"] is None
    res = client.post("/api/school/readiness/mocks", headers=h, json={
        "title": "Mock 1", "class_ids": [c], "count": 10, "duration_minutes": 60, "starts_in_minutes": 5})
    assert res.status_code == 422 and "approved" in res.text
    assert client.get("/api/student/readiness").json() == {"readiness": None}
