"""The daily register: taking it, correcting it, totals, risk and report cards."""

from datetime import date, timedelta

import pytest

from studyassistant.domain.errors import NotFound, PermissionDenied, ValidationFailed
from studyassistant.domain.school.attendance import Risk, Summary

from .test_api import admin_token, auth, client  # noqa: F401 (fixtures)
from .test_learning import school, svc  # noqa: F401 (fixtures)


def test_risk_levels_follow_the_share_of_days_missed():
    assert Summary(4, 4).risk is None                       # too few days to judge
    assert Summary(20, 0, 3).risk == Risk.OK                # late is not missed
    assert Summary(20, 1).risk == Risk.EARLY
    assert Summary(20, 1, 0, 1).risk == Risk.APPROACHING     # excused days count as missed
    assert Summary(20, 3).risk == Risk.CHRONIC and Summary(20, 3).missed_percent == 15.0


def school_days(today: date, n: int) -> list[date]:
    days, d = [], today
    while len(days) < n:
        if d.weekday() < 5:
            days.append(d)
        d -= timedelta(days=1)
    return days


def test_teachers_take_the_register_and_leaders_see_totals(svc, school, clock):  # noqa: F811
    teacher, a, b, sara, abebe = school["teacher"], school["7A"], school["7B"], school["sara"], school["abebe"]
    today = clock.today()
    first = svc.attendance.register(teacher, a.id, today)
    assert not first.taken and [r.mark for r in first.rows] == [None, None]
    taken = svc.attendance.save(teacher, a.id, today, {sara.id: ("absent", "  sick  ")})
    marks = {r.entry.student.full_name: r.mark for r in taken.rows}
    assert taken.taken and marks["Abebe"].mark == "present" and (marks["Sara"].mark, marks["Sara"].note) == ("absent", "sick")
    svc.attendance.save(teacher, a.id, today, {sara.id: ("excused", "sick")})          # corrected
    log = svc.audit.recent(school["admin"], 2)
    assert [e.action for e in log] == ["attendance.corrected", "attendance.taken"] and log[0].details["changed"] == 1

    for day in school_days(today, 10)[1:]:
        svc.attendance.save(teacher, a.id, day, {sara.id: ("absent", "")} if day.day % 3 == 0 else {})
    totals = {r.entry.student.full_name: r.summary for r in svc.attendance.totals(school["admin"], a.id).rows}
    assert totals["Abebe"] == Summary(10) and totals["Abebe"].risk == Risk.OK
    assert totals["Sara"].missed >= 1 and totals["Sara"].risk in {Risk.EARLY, Risk.APPROACHING, Risk.CHRONIC}

    with pytest.raises(PermissionDenied):
        svc.attendance.register(teacher, b.id, today)                    # not their class
    with pytest.raises(ValidationFailed, match="not come yet"):
        svc.attendance.register(teacher, a.id, today + timedelta(days=1))
    with pytest.raises(ValidationFailed, match="Sunday"):
        svc.attendance.register(teacher, a.id, next(today - timedelta(days=i) for i in range(7) if (today - timedelta(days=i)).weekday() == 6))
    with pytest.raises(NotFound):
        svc.attendance.save(teacher, a.id, today, {"someone-else": ("absent", "")})
    with pytest.raises(ValidationFailed):
        svc.attendance.save(teacher, a.id, today, {sara.id: ("asleep", "")})


def test_absent_days_appear_on_report_cards(svc, school, clock):  # noqa: F811
    from studyassistant.application.school.gradebook import ComponentInput

    admin, teacher, a, sara = school["admin"], school["teacher"], school["7A"], school["sara"]
    term = svc.academic.current_year().terms[0]
    maths = svc.academic.subjects()[0]
    svc.gradebook.set_plan(admin, maths.id, "7", term.id, [ComponentInput("Final", 100, 100)])
    day = max(d for d in school_days(clock.today(), 40) if term.starts_on <= d <= term.ends_on)
    svc.attendance.save(teacher, a.id, day, {sara.id: ("absent", "")})
    card = next(c for c in svc.report_cards.for_class(admin, a.id).cards if c.entry.student.id == sara.id)
    assert (card.terms[0].attendance.days, card.terms[0].attendance.missed) == (1, 1)


def test_attendance_over_http(client, admin_token):  # noqa: F811
    h = auth(admin_token)
    year = client.post("/api/school/years", headers=h, json={
        "ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30", "make_current": True}).json()
    a = client.post("/api/school/classes", headers=h, json={"academic_year_id": year["id"], "grade": "7", "name": "A"}).json()
    url = f"/api/school/classes/{a['id']}/attendance"
    assert client.get(url).status_code == 401
    assert client.get(url, headers=h).json()["rows"] == []
    day = client.get(f"{url}/2019-01-02", headers=h).json()
    assert day["day"]["ec"] == "2019-01-02" and not day["taken"] and day["rows"] == []
    r = client.put(f"{url}/2019-01-02", headers=h, json={"marks": []})
    assert r.status_code == 422 and "no students" in r.json()["error"]["message"]
    assert client.put(f"{url}/2019-01-02", headers=h, json={"marks": [{"student_id": "x", "mark": "asleep"}]}).status_code == 422
    sheet = client.get(f"/api/school/classes/{a['id']}/attendance.xlsx", headers=h)
    assert sheet.status_code == 200 and sheet.content[:2] == b"PK"
