"""Domain rules: Ethiopian calendar, entities and role permissions. No database."""

from datetime import date, timedelta

import pytest

from studyassistant.domain.calendar import EthiopianDate, is_leap_year, new_year
from studyassistant.domain.errors import ValidationFailed
from studyassistant.domain.school.entities import AcademicYear, ClassSection, Staff, Subject, Term
from studyassistant.domain.school.roles import Permission, Role, permissions_for


@pytest.mark.parametrize(
    ("gregorian", "ethiopian"),
    [
        (date(2023, 9, 12), "2016-01-01"),  # new year after an Ethiopian leap year
        (date(2024, 9, 11), "2017-01-01"),
        (date(2026, 9, 11), "2019-01-01"),
        (date(2027, 1, 7), "2019-04-29"),  # Genna (Ethiopian Christmas)
        (date(2023, 9, 11), "2015-13-06"),  # Pagume 6 in a leap year
    ],
)
def test_known_dates(gregorian, ethiopian):
    assert EthiopianDate.from_gregorian(gregorian).iso() == ethiopian
    assert EthiopianDate.parse(ethiopian).to_gregorian() == gregorian


def test_every_day_round_trips():
    day = date(1990, 1, 1)
    while day < date(2060, 1, 1):
        assert EthiopianDate.from_gregorian(day).to_gregorian() == day
        day += timedelta(days=1)


def test_invalid_ethiopian_dates_are_rejected():
    assert is_leap_year(2015) and not is_leap_year(2016)
    with pytest.raises(ValidationFailed):
        EthiopianDate(2016, 13, 6)  # Pagume has 5 days in 2016
    with pytest.raises(ValidationFailed):
        EthiopianDate(2019, 1, 31)
    with pytest.raises(ValidationFailed):
        EthiopianDate.parse("11/09/2026")


def test_labels_in_both_languages():
    d = EthiopianDate(2019, 4, 10)
    assert d.label() == "Tahsas 10, 2019"
    assert d.label("am") == "ታኅሣሥ 10, 2019"
    assert new_year(2019) == date(2026, 9, 11)


def test_academic_year_rules():
    start, end = new_year(2019), new_year(2019) + timedelta(days=300)
    year = AcademicYear("y", 2019, start, end, terms=(
        Term("t1", "y", 1, "Semester 1", start, start + timedelta(days=140)),
        Term("t2", "y", 2, "Semester 2", start + timedelta(days=141), end),
    ))
    assert year.label == "2019 E.C."
    with pytest.raises(ValidationFailed, match="must start in 2018"):
        AcademicYear("y", 2018, start, end)
    with pytest.raises(ValidationFailed, match="overlaps"):
        AcademicYear("y", 2019, start, end, terms=(
            Term("t1", "y", 1, "S1", start, start + timedelta(days=150)),
            Term("t2", "y", 2, "S2", start + timedelta(days=100), end),
        ))


def test_entities_normalise_and_validate():
    section = ClassSection("c", "y", " 8", "b")
    assert (section.grade, section.name, section.label) == ("8", "B", "8B")
    assert ClassSection("c", "y", "kg2", "A").grade == "KG2"
    with pytest.raises(ValidationFailed):
        ClassSection("c", "y", "13", "A")
    assert Subject("s", "math", "Mathematics").code == "MATH"
    assert Staff("s", "Abebe Kebede", "Abebe.K").username == "abebe.k"
    with pytest.raises(ValidationFailed):
        Staff("s", "Abebe", "a b")


def test_role_permissions():
    teacher = Staff("s", "T", "teacher1", frozenset({Role.TEACHER}))
    assert teacher.can(Permission.MARKS_ENTER) and not teacher.can(Permission.STAFF_MANAGE)
    admin = Staff("a", "A", "admin1", frozenset({Role.ADMIN}))
    assert admin.can(Permission.STAFF_MANAGE) and admin.can(Permission.AUDIT_VIEW)
    assert not admin.can(Permission.MARKS_ENTER)  # directors view marks, teachers enter them
    lab = permissions_for({Role.LAB_COORDINATOR})
    assert Permission.SYSTEM_MANAGE in lab and Permission.INSIGHTS_VIEW not in lab
    inactive = Staff("x", "X", "gone1", frozenset({Role.ADMIN}), active=False)
    assert inactive.permissions == frozenset()
