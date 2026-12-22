"""Syllabus coverage: the plan needs no setup, teachers tick sections, the school sees who is behind."""

from datetime import date, timedelta

import pytest

from studyassistant.application.school.academic import ec_date
from studyassistant.db import Database
from studyassistant.domain.errors import NotFound, PermissionDenied, ValidationFailed
from studyassistant.domain.school.coverage import (
    DAYS_PER_WEEK,
    ON_TRACK_WEEKS,
    Progress,
    Status,
    build_plan,
    check_finish_date,
    school_days,
)
from studyassistant.domain.school.entities import AcademicYear, Term
from studyassistant.domain.school.learning import CatalogSection, CatalogUnit

from .test_api import admin_token, auth, client  # noqa: F401 (fixtures)
from .test_learning import school, svc  # noqa: F401 (fixtures)
from .test_tutoring import tutoring  # noqa: F401 (fixture)

MONDAY = date(2026, 9, 14)


def unit(number, sections):
    return CatalogUnit(f"u{number}", "7", number, f"Unit {number}",
                       tuple(CatalogSection(f"u{number}:{n}", f"{number}.{n}", "x") for n in range(sections)))


def weeks(n):
    """``n`` full school weeks from MONDAY."""
    return tuple(MONDAY + timedelta(days=7 * w + d) for w in range(n) for d in range(DAYS_PER_WEEK))


UNITS = [unit(1, 2), unit(2, 4), unit(3, 2)]        # 8 sections


# ------------------------------------------------------------------ the rules


def test_school_days_are_weekdays_in_the_terms_or_in_the_year_without_terms():
    end = MONDAY + timedelta(days=27)
    terms = (Term("t1", "y", 1, "Semester 1", MONDAY, MONDAY + timedelta(days=6)),
             Term("t2", "y", 2, "Semester 2", MONDAY + timedelta(days=21), end))
    assert len(school_days(AcademicYear("y", 2019, MONDAY, end, terms=terms))) == 10      # the break is left out
    days = school_days(AcademicYear("y", 2019, MONDAY, end))
    assert days == weeks(4) and all(d.weekday() < 5 for d in days)


def test_sections_are_spread_evenly_over_the_school_days():
    plan = build_plan(UNITS, weeks(8), {})
    assert plan.due == (5, 10, 15, 20, 25, 30, 35, 40)
    assert plan.due_on(0) == MONDAY + timedelta(days=4)
    assert build_plan(UNITS, weeks(1), {}).due[-1] == 5                                    # more sections than days
    assert build_plan([], weeks(1), {}).progress(0, MONDAY).total == 0


def test_a_units_own_finish_date_moves_the_units_around_it():
    days = weeks(8)
    plan = build_plan(UNITS, days, {"u2": days[29]})
    assert plan.due == (5, 10, 15, 20, 25, 30, 35, 40)                                     # the same as the even spread
    plan = build_plan(UNITS, days, {"u2": days[11]})
    assert plan.due == (2, 4, 6, 8, 10, 12, 26, 40) and plan.dated_units == {"u2"}
    # dates that went out of order (a hidden unit shown again) do not break the plan
    plan = build_plan(UNITS, days, {"u1": days[20], "u2": days[11]})
    assert plan.dated_units == {"u1"} and list(plan.due) == sorted(plan.due) and plan.due[-1] == 40


def test_finish_dates_out_of_order_are_refused_with_the_reason():
    days = weeks(8)
    dates = {"u1": days[9]}
    check_finish_date(UNITS, days, dates, UNITS[1], days[10])
    with pytest.raises(ValidationFailed, match="Unit 2 must finish after Unit 1"):
        check_finish_date(UNITS, days, dates, UNITS[1], days[9])
    with pytest.raises(ValidationFailed, match="Unit 2 must finish after Unit 1"):          # no school day in between
        check_finish_date(UNITS, days, dates, UNITS[1], days[9] + timedelta(days=1))
    with pytest.raises(ValidationFailed, match="Unit 1 must finish before Unit 3"):
        check_finish_date(UNITS, days, {"u3": days[4]}, UNITS[0], days[4])
    with pytest.raises(ValidationFailed, match="also need time"):
        check_finish_date(UNITS, days, {}, UNITS[1], days[-1])
    check_finish_date(UNITS, days, {}, UNITS[2], days[-1])
    with pytest.raises(ValidationFailed, match="in the school year"):
        check_finish_date(UNITS, days, {}, UNITS[0], days[-1] + timedelta(days=30))


def test_status_is_the_time_from_the_plan():
    days = weeks(8)                                                                        # one section a week
    plan = build_plan(UNITS, days, {})
    today = days[19]                                                                       # four sections expected

    def at(taught, day=today):
        p = plan.progress(taught, day)
        return p.expected, p.weeks, p.status

    assert at(4) == (4, 0, Status.ON_TRACK)
    assert at(3) == (4, 0, Status.ON_TRACK)                                                # due today
    assert at(2) == (4, -1, Status.ON_TRACK)
    assert at(1) == (4, -2, Status.BEHIND)
    assert at(5) == (4, 1, Status.ON_TRACK)
    assert at(6) == (4, 2, Status.AHEAD)
    assert at(0)[2] == Status.NOT_STARTED                                                  # we cannot tell: not "behind"
    assert at(3, days[-1] + timedelta(days=60))[0] == 8                                    # the year is over
    assert Progress(8, 1, 2, -ON_TRACK_WEEKS).status == Status.ON_TRACK
    assert Progress(8, 1, 2, -ON_TRACK_WEEKS - 0.2).status == Status.BEHIND
    assert (Progress(8, 1, 2).percent, Progress(8, 1, 2).expected_percent) == (12, 25)


# -------------------------------------------------------------- the use cases


def taught(coverage):
    return {s.section.id: s.taught.taught_on for u in coverage.units for s in u.sections if s.taught}


def test_a_teacher_marks_and_unmarks_sections(svc, school, clock):  # noqa: F811
    teacher, a, today = school["teacher"], school["7A"].id, clock.today()
    fresh = svc.coverage.for_class(teacher, a)
    assert [u.unit.id for u in fresh.units] == ["g7:u1", "g7:u2"] and fresh.progress.status == Status.NOT_STARTED

    svc.coverage.mark_section(teacher, a, "g7:u1:s1.1", ec_date("2019-02-01"))
    svc.coverage.mark_section(school["admin"], a, "g7:u1:s1.1")                            # a second tap keeps the date
    svc.coverage.mark_unit(teacher, a, "g7:u1")                                            # only what is left
    after = svc.coverage.for_class(teacher, a)
    assert taught(after) == {"g7:u1:s1.1": ec_date("2019-02-01"), "g7:u1:s1.2": today}
    assert after.units[0].sections[0].taught.marked_by == teacher.id and after.progress.taught == 2

    svc.coverage.mark_section(teacher, a, "g7:u1:s1.1", ec_date("2019-02-05"))             # the day corrected
    svc.coverage.unmark_section(teacher, a, "g7:u1:s1.2")
    svc.coverage.unmark_section(teacher, a, "g7:u1:s1.2")
    assert taught(svc.coverage.for_class(teacher, a)) == {"g7:u1:s1.1": ec_date("2019-02-05")}

    with pytest.raises(ValidationFailed, match="not come yet"):
        svc.coverage.mark_section(teacher, a, "g7:u2:s2.1", today + timedelta(days=1))
    with pytest.raises(ValidationFailed, match="outside"):
        svc.coverage.mark_section(teacher, a, "g7:u2:s2.1", ec_date("2018-10-01"))
    with pytest.raises(NotFound):
        svc.coverage.mark_section(teacher, a, "g8:u1:s1.1")                                # another grade's book
    with pytest.raises(NotFound):
        svc.coverage.mark_unit(teacher, a, "g8:u1")


def test_only_the_classes_own_teachers_and_the_school_leaders(svc, school):  # noqa: F811
    teacher, admin, b = school["teacher"], school["admin"], school["7B"].id
    lab = svc.staff.create(admin, "Yared Lemma", "yared", "temporary1", ["lab_coordinator"])
    for call in (lambda: svc.coverage.for_class(teacher, b), lambda: svc.coverage.mark_section(teacher, b, "g7:u1:s1.1"),
                 lambda: svc.coverage.unmark_section(teacher, b, "g7:u1:s1.1"), lambda: svc.coverage.mark_unit(teacher, b, "g7:u1"),
                 lambda: svc.coverage.set_finish_date(teacher, b, "g7:u1", None),
                 lambda: svc.coverage.overview(lab), lambda: svc.coverage.for_class(lab, b)):
        with pytest.raises(PermissionDenied):
            call()
    svc.coverage.mark_section(admin, b, "g7:u1:s1.1")
    assert svc.coverage.for_class(admin, b).progress.taught == 1


def test_a_unit_can_have_its_own_finish_date(svc, school):  # noqa: F811
    teacher, a = school["teacher"], school["7A"].id
    svc.coverage.set_finish_date(teacher, a, "g7:u1", ec_date("2019-02-01"))
    u1, u2 = svc.coverage.for_class(teacher, a).units
    assert u1.finish_on == u1.own_date == ec_date("2019-02-01") and u2.own_date is None and u2.finish_on > u1.finish_on
    with pytest.raises(ValidationFailed, match="Unit 2 must finish after Unit 1"):
        svc.coverage.set_finish_date(teacher, a, "g7:u2", ec_date("2019-01-20"))
    svc.coverage.set_finish_date(teacher, a, "g7:u1", None)
    assert svc.coverage.for_class(teacher, a).units[0].own_date is None


def test_hidden_units_are_not_counted(svc, school, engine):  # noqa: F811
    teacher, a = school["teacher"], school["7A"].id
    svc.coverage.mark_unit(teacher, a, "g7:u2")
    Database(engine).set_unit_hidden("g7:u2", True)
    c = svc.coverage.for_class(teacher, a)
    assert [u.unit.id for u in c.units] == ["g7:u1"] and [u.id for u in c.hidden] == ["g7:u2"]
    assert (c.progress.total, c.progress.taught) == (2, 0)
    svc.learning.set_unit_hidden(teacher, a, "g7:u2", False)                               # shown again for this class
    assert svc.coverage.for_class(teacher, a).progress.taught == 1


def test_the_overview_puts_the_most_behind_first_and_unmarked_classes_last(svc, school, clock):  # noqa: F811
    admin, teacher, a, b = school["admin"], school["teacher"], school["7A"], school["7B"]
    c = svc.academic.create_class(admin, a.academic_year_id, "7", "C")
    svc.academic.create_class(admin, a.academic_year_id, "5", "A")                         # no textbook: no row
    clock.t += 150 * 86400                                                                 # late in the year
    svc.coverage.mark_unit(admin, c.id, "g7:u1")
    svc.coverage.mark_section(admin, b.id, "g7:u1:s1.1")
    rows = svc.coverage.overview(admin)
    assert [(r.section.label, r.progress.status) for r in rows] == [
        ("7B", Status.BEHIND), ("7C", Status.ON_TRACK), ("7A", Status.NOT_STARTED)]
    assert rows[0].last_marked_on == clock.today() and rows[2].last_marked_on is None
    assert [r.section.label for r in svc.coverage.overview(teacher)] == ["7A"]             # their own class only


def test_a_tutoring_group_is_its_tutors_alone(svc, tutoring):  # noqa: F811
    teacher, admin, group = tutoring["teacher"], tutoring["admin"], tutoring["group"]
    svc.coverage.mark_section(teacher, group.id, "g7:u1:s1.1")
    assert group.id in {r.section.id for r in svc.coverage.overview(teacher)}
    assert group.id not in {r.section.id for r in svc.coverage.overview(admin)}
    with pytest.raises(PermissionDenied):
        svc.coverage.for_class(admin, group.id)
    svc.tutoring.delete(teacher, group.id)                                                 # its marks go with it


def test_coverage_over_http(client, admin_token):  # noqa: F811
    h = auth(admin_token)
    assert client.get("/api/school/coverage").status_code == 401
    assert client.get("/api/school/coverage", headers=h).json() == {"classes": []}         # no year yet
    year = client.post("/api/school/years", headers=h, json={
        "ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30", "make_current": True}).json()["id"]
    c = client.post("/api/school/classes", headers=h, json={"academic_year_id": year, "grade": "7", "name": "A"}).json()["id"]
    page = f"/api/school/coverage/classes/{c}"
    first = client.get(page, headers=h).json()["units"][0]
    section = first["sections"][0]["id"]

    body = client.put(f"{page}/sections/{section}", headers=h, json={"date": "2019-01-05"}).json()
    mark = body["units"][0]["sections"][0]["taught"]
    assert mark["on"]["ec"] == "2019-01-05" and mark["by"] and body["progress"]["taught"] == 1
    assert client.put(f"{page}/sections/{section}", headers=h, json={"date": "soon"}).status_code == 422
    assert client.get("/api/school/coverage", headers=h).json()["classes"][0]["taught"] == 1
    assert client.delete(f"{page}/sections/{section}", headers=h).json()["progress"]["status"] == "not_started"

    body = client.put(f"{page}/units/{first['id']}/finish-date", headers=h, json={"date": "2019-02-01"}).json()
    assert body["units"][0]["own_date"] and body["units"][0]["finish_on"]["ec"] == "2019-02-01"
    body = client.put(f"{page}/units/{first['id']}/taught", headers=h, json={"date": "2019-01-05"}).json()
    assert all(s["taught"] for s in body["units"][0]["sections"])
