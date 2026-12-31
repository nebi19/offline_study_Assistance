"""Students at risk: missing school, low marks, no practice."""

import pytest

from studyassistant.application.school.gradebook import ComponentInput, MarkInput
from studyassistant.domain.errors import PermissionDenied
from studyassistant.domain.school.early_warning import Level, Sign, marks_so_far
from studyassistant.domain.school.gradebook import Component

from .test_api import admin_token, auth, client  # noqa: F401 (fixtures)
from .test_attendance import school_days
from .test_learning import school, svc  # noqa: F401 (fixtures)


def test_marks_are_judged_on_what_is_entered():
    parts = [Component("a", "Test", 20, 20), Component("b", "Final", 80, 100)]
    assert marks_so_far(parts, {"a": 8}) is None                  # only 20% of the subject marked
    assert marks_so_far(parts, {"b": 40}) == 40.0
    assert marks_so_far(parts, {"a": 20, "b": 30}) == 44.0


def test_students_at_risk(svc, school, clock):  # noqa: F811
    admin, teacher, a, sara, abebe = school["admin"], school["teacher"], school["7A"], school["sara"], school["abebe"]
    year = svc.academic.current_year()
    term = next(t for t in year.terms if t.starts_on <= clock.today() <= t.ends_on)
    maths = svc.academic.subjects()[0]
    plan = svc.gradebook.set_plan(admin, maths.id, "7", term.id, [ComponentInput("Mid", 40, 40), ComponentInput("Final", 60, 100)])
    svc.gradebook.save_marks(teacher, a.id, maths.id, term.id, [MarkInput(sara.id, plan[0].id, "12"), MarkInput(abebe.id, plan[0].id, "30")])
    days = [d for d in school_days(clock.today(), 10) if d >= year.starts_on]
    for i, day in enumerate(days):
        svc.attendance.save(teacher, a.id, day, {abebe.id: ("absent", "")} if i < 2 else {})

    r = svc.early_warning.students_at_risk(teacher, a.id)
    assert r.term.id == term.id and r.students == 2 and not r.practice_checked
    found = {x.entry.student.full_name: x for x in r.at_risk}
    assert [x.sign for x in found["Sara"].reasons] == [Sign.MARKS] and found["Sara"].reasons[0].level == Level.HIGH   # 30%
    assert "Mathematics 30%" in found["Sara"].reasons[0].text
    assert [x.sign for x in found["Abebe"].reasons] == [Sign.ATTENDANCE]          # 2 of 10 days: chronic
    assert found["Abebe"].reasons[0].text.startswith("Missed 2 of 10")

    school_wide = svc.early_warning.students_at_risk(admin)
    assert len(school_wide.classes) == 2 and len(school_wide.at_risk) == 2
    with pytest.raises(PermissionDenied):
        svc.early_warning.students_at_risk(teacher)                       # the whole school is for leaders
    with pytest.raises(PermissionDenied):
        svc.early_warning.students_at_risk(teacher, school["7B"].id)


def test_at_risk_over_http(client, admin_token):  # noqa: F811
    h = auth(admin_token)
    assert client.get("/api/school/at-risk").status_code == 401
    assert client.get("/api/school/at-risk", headers=h).status_code == 404      # no academic year yet
    client.post("/api/school/years", headers=h, json={"ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30", "make_current": True})
    r = client.get("/api/school/at-risk", headers=h).json()
    assert r["at_risk"] == [] and r["students"] == 0 and r["term"]["sequence"] in (1, 2)
