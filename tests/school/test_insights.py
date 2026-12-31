"""Insights per section, student and school; live class; Excel files."""

import pytest

from studyassistant.application.school.learning import AssignmentInput
from studyassistant.application.tables import Sheet
from studyassistant.db import Database
from studyassistant.domain.errors import PermissionDenied, ValidationFailed
from studyassistant.domain.school.insights import Period, Tally, group_questions, topic_key, weakest
from studyassistant.infrastructure.xlsx import read_xlsx, write_xlsx

from .test_learning import approve_questions, school, svc  # noqa: F401  (fixtures)

S1, S2 = "g7:u1:s1.1", "g7:u1:s1.2"


def test_near_identical_questions_are_grouped():
    assert topic_key("What is a proper subset?") == topic_key("define  PROPER subset")
    assert topic_key("What is 2 + 3?") != topic_key("What is 3 - 2?")
    assert topic_key("why?")  # never empty
    groups = group_questions([("Define a set", True), ("what is a set?", False), ("Integers?", True)])
    assert (groups[0].question, groups[0].count, groups[0].answered) == ("Define a set", 2, False)


def test_weak_sections_need_enough_answers():
    assert weakest({"few": Tally(quiz_answers=4), "weak": Tally(quiz_answers=10, quiz_correct=3),
                    "fine": Tally(exercises=10, exercises_correct=9)}) == {"weak"}


@pytest.fixture
def busy(svc, school, engine, clock):  # noqa: F811
    """7A did some work: Sara asked, read and took a quiz; an anonymous device asked too."""
    svc.academic.update_school(school["admin"], {"student_mode": "signed_in"}, guardian_consent_confirmed=True)
    db, a, sara = Database(engine), school["7A"].id, school["sara"].id
    who = {"class_section_id": a, "student_id": sara}
    db.log_question("g7:u1", "What is a set?", "en", True, section_id=S1, **who)
    db.log_question("g7:u1", "Define a set", "en", True, section_id=S1, class_section_id=a)
    db.log_question("g7:u1", "Who won the match?", "en", False, class_section_id=a)
    db.save_quiz("q1", "g7:u1", "en", [])
    db.log_attempt("q1", 1, 6, answers=[(S1, True)] + [(S2, False)] * 5, **who)
    db.log_exercise("g7:u1", True, section_id=S1, **who)
    db.log_exercise("g7:u1", None, section_id=S1, **who)  # not marked: not counted
    engine.execute("INSERT INTO section_progress VALUES (?, ?, 'g7:u1', ?, ?)", (sara, S1, a, __import__("time").time()))
    clock.t = __import__("time").time()
    return school


def test_class_insights_per_section(svc, busy):  # noqa: F811
    data = svc.insights.class_insights(busy["teacher"], busy["7A"].id)
    first, second, loose = data.units[0].sections
    assert (first.read_by, first.tally.questions, first.tally.quiz_percent, first.tally.exercises) == (1, 2, 100.0, 1)
    assert first.asked[0].count == 2
    assert second.weak and second.tally.quiz_percent == 0.0 and not first.weak
    assert loose.section is None and loose.tally.unanswered == 1
    assert [(e.student.full_name, seen) for e, seen in data.inactive] == [("Abebe", None)]

    with pytest.raises(PermissionDenied):
        svc.insights.class_insights(busy["teacher"], busy["7B"].id)
    name, sheets = svc.insights.class_insights_sheets(busy["teacher"], busy["7A"].id)
    assert name == "7A" and [s.name for s in sheets] == ["Sections", "Questions", "Not active"]


def test_periods_and_hidden_question_text(svc, busy):  # noqa: F811
    from datetime import date

    old = Period(date(2020, 1, 1), date(2020, 2, 1))
    data = svc.insights.class_insights(busy["teacher"], busy["7A"].id, old)
    assert data.units[0].tally == Tally()
    with pytest.raises(ValidationFailed):
        Period(date(2020, 2, 1), date(2020, 1, 1))
    svc.academic.update_school(busy["admin"], {"show_question_text": False})
    data = svc.insights.class_insights(busy["teacher"], busy["7A"].id)
    assert not data.shows_questions and all(not s.asked for u in data.units for s in u.sections)


def test_student_report_and_live_class(svc, busy, clock):  # noqa: F811
    a, sara = busy["7A"], busy["sara"]
    report = svc.insights.student_report(busy["teacher"], sara.id)
    assert report.units[0].sections[0].read_by == 1 and report.quizzes[0][1].score == 1 and report.visits == 0
    assert report.units[0].sections[0].tally.questions == 1  # only Sara's own

    [card] = svc.students.issue_cards(busy["teacher"], a.id, [sara.id])
    token, _, _ = svc.student_auth.login(card.login_id, card.password)
    svc.student_auth.change_password(token, card.password, "sara-secret")
    clock.t += 120
    svc.student_auth.learner(token)
    _, signed_in, rows, _ = svc.insights.live(busy["teacher"], a.id)
    assert signed_in and [(r.entry.student.full_name, r.here_now) for r in rows] == [("Abebe", False), ("Sara", True)]
    clock.t += 600
    assert not any(r.here_now for r in svc.insights.live(busy["teacher"], a.id)[2])
    assert svc.insights.student_report(busy["teacher"], sara.id).visits == 1


def test_a_class_that_only_read_or_signed_in_is_in_use(svc, busy, engine, clock):  # noqa: F811
    b = busy["7B"].id
    before = {c.section.label: c.totals for c in svc.insights.school_overview(busy["admin"], Period()).classes}
    assert before["7A"].active_students == 1 and before["7B"].last_activity is None
    engine.execute("INSERT INTO section_progress VALUES (?, ?, 'g7:u1', ?, ?)", (busy["sara"].id, S2, b, clock.t))
    svc.students.ctx.activity.start_visit(busy["sara"].id, b, clock.t + 5)
    totals = next(c.totals for c in svc.insights.school_overview(busy["admin"], Period()).classes if c.section.label == "7B")
    assert (totals.active_students, totals.visits, totals.last_activity) == (1, 1, clock.t + 5)


def test_school_overview(svc, busy):  # noqa: F811
    approve_questions(svc, busy["admin"])
    svc.learning.create_assignment(busy["teacher"], busy["7A"].id, AssignmentInput("quiz", "g7:u1"))
    data = svc.insights.school_overview(busy["admin"], Period())
    a = data.classes[0]
    assert (a.section.label, a.students, a.totals.questions, a.totals.quizzes, a.totals.quiz_average) == ("7A", 2, 3, 1, 16.7)
    assert data.units[0][1].quiz_answers == 6
    assert next(w for s, w, _ in data.staff if s.id == busy["teacher"].id) == {"assignments": 1}
    with pytest.raises(PermissionDenied):
        svc.insights.school_overview(busy["teacher"])


# ------------------------------------------------------------------- Excel


def test_excel_round_trip_keeps_amharic_and_never_writes_formulas():
    data = write_xlsx([Sheet("7A: marks/1", ["No.", "Name", "Mark"], [[1, "አበበ ከበደ", 12.5], [2, '=HYPERLINK("x")', None], [3, "A & <B>", 0]])])
    assert read_xlsx(data) == [["No.", "Name", "Mark"], ["1", "አበበ ከበደ", "12.5"], ["2", '=HYPERLINK("x")'], ["3", "A & <B>", "0"]]
    import io, zipfile
    assert b"<f>" not in zipfile.ZipFile(io.BytesIO(data)).read("xl/worksheets/sheet1.xml")


def test_excel_reads_shared_strings_and_refuses_bad_files():
    import io, zipfile

    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    src = zipfile.ZipFile(io.BytesIO(write_xlsx([Sheet("a", ["x"], [])])))
    parts = {n: src.read(n) for n in src.namelist()}
    parts["xl/sharedStrings.xml"] = f"<sst {ns}><si><r><t>Mid</t></r><r><t> test</t></r></si></sst>".encode()
    parts["xl/worksheets/sheet1.xml"] = f'<worksheet {ns}><sheetData><row r="2"><c r="C2" t="s"><v>0</v></c><c r="D2"><v>7.0</v></c></row></sheetData></worksheet>'.encode()

    def pack(p):
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w") as z:
            for n, d in p.items():
                z.writestr(n, d)
        return out.getvalue()

    assert read_xlsx(pack(parts)) == [[], ["", "", "Mid test", "7"]]
    bomb = {**parts, "xl/worksheets/sheet1.xml": b'<!DOCTYPE x [<!ENTITY a "b">]><worksheet/>'}
    for bad in (b"not a zip", pack(bomb), pack({"a.txt": b"x"})):
        with pytest.raises(ValidationFailed):
            read_xlsx(bad)
