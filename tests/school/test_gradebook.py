"""Gradebook: plan, marks, quiz marks, submit/lock, results, Excel import."""

import pytest

from studyassistant.application.school.gradebook import ComponentInput, MarkInput
from studyassistant.application.school.learning import AssignmentInput
from studyassistant.db import Database
from studyassistant.domain.errors import Conflict, NotFound, PermissionDenied, ValidationFailed

from .test_learning import approve_questions, school, svc  # noqa: F401  (fixtures)

PLAN = [ComponentInput("Quizzes", 20, 10), ComponentInput("Mid test", 30, 50), ComponentInput("Final", 50, 100)]


@pytest.fixture
def book(svc, school):  # noqa: F811
    admin, a = school["admin"], school["7A"]
    maths = svc.academic.subjects()[0]
    term = svc.academic.current_year().terms[0]
    plan = svc.gradebook.set_plan(admin, maths.id, "7", term.id, PLAN)
    return {**school, "key": (a.id, maths.id, term.id), "maths": maths, "term": term, "plan": {c.name: c.id for c in plan}}


def enter(svc, b, marks, actor="teacher"):  # noqa: F811
    return svc.gradebook.save_marks(b[actor], *b["key"], [MarkInput(b[who].id, b["plan"][c], v) for who, c, v in marks])


def row(sheet, name):
    return next(r for r in sheet.rows if r.entry.student.full_name == name)


def test_plan_rules(svc, book):  # noqa: F811
    admin, teacher, (_, maths, term) = book["admin"], book["teacher"], book["key"]
    with pytest.raises(PermissionDenied):
        svc.gradebook.set_plan(teacher, maths, "7", term, PLAN)
    with pytest.raises(ValidationFailed, match="add up to 100%, not 50%"):
        svc.gradebook.set_plan(admin, maths, "7", term, PLAN[:2])
    with pytest.raises(ValidationFailed, match="same name"):
        svc.gradebook.set_plan(admin, maths, "7", term, [ComponentInput("Test", 50, 10), ComponentInput("test", 50, 10)])
    enter(svc, book, [("sara", "Mid test", "45")])
    ids = book["plan"]
    keep = [ComponentInput("Quizzes", 20, 10, ids["Quizzes"]), ComponentInput("Mid exam", 30, 50, ids["Mid test"]),
            ComponentInput("Final", 50, 100, ids["Final"])]
    assert [c.name for c in svc.gradebook.set_plan(admin, maths, "7", term, keep)] == ["Quizzes", "Mid exam", "Final"]
    with pytest.raises(Conflict, match="cannot be removed"):
        svc.gradebook.set_plan(admin, maths, "7", term, [ComponentInput("Final", 100, 100, ids["Final"])])
    with pytest.raises(Conflict, match="mark of 45"):
        svc.gradebook.set_plan(admin, maths, "7", term, [keep[0], ComponentInput("Mid", 30, 40, ids["Mid test"]), keep[2]])


def test_marks_totals_and_log(svc, book):  # noqa: F811
    sheet = enter(svc, book, [("sara", "Mid test", "40"), ("sara", "Final", "80,5"), ("sara", "Quizzes", "5"), ("abebe", "Final", "50")])
    assert (row(sheet, "Sara").total, row(sheet, "Sara").missing) == (10 + 24 + 40.25, 0)
    assert (row(sheet, "Abebe").total, row(sheet, "Abebe").missing) == (25.0, 2)
    for bad in ("51", "-1", "abc", "nan"):
        with pytest.raises(ValidationFailed):
            enter(svc, book, [("abebe", "Quizzes", "3"), ("abebe", "Mid test", bad)])
    assert row(svc.gradebook.mark_list(book["teacher"], *book["key"]), "Abebe").missing == 2  # all or nothing
    enter(svc, book, [("sara", "Mid test", "42"), ("sara", "Final", "")])
    entry = svc.audit.recent(book["admin"], 1)[0]
    assert entry.action == "marks.saved" and entry.details["changed"] == ["No. 2, Mid test: 40 → 42", "No. 2, Final: 80.5 → empty"]


def test_who_may_see_and_enter(svc, book):  # noqa: F811
    a, maths, term = book["key"]
    with pytest.raises(PermissionDenied):  # directors see marks but do not enter them
        enter(svc, book, [("sara", "Final", "50")], actor="admin")
    assert not svc.gradebook.mark_list(book["admin"], a, maths, term).can_edit
    other = svc.staff.create(book["admin"], "Hana Girma", "hana", "temporary1", ["homeroom"])
    with pytest.raises(PermissionDenied):
        svc.gradebook.mark_list(other, a, maths, term)
    svc.academic.set_homeroom(book["admin"], a, other.id)
    assert not svc.gradebook.mark_list(other, a, maths, term).can_edit  # sees all subjects, enters only their own
    assert svc.gradebook.results(other, a, term)[2] == [book["maths"]]
    with pytest.raises(PermissionDenied):
        svc.gradebook.results(book["teacher"], a, term)


def test_app_quizzes_fill_in_marks_until_submitted(svc, book, engine):  # noqa: F811
    teacher, db, a = book["teacher"], Database(engine), book["7A"].id
    approve_questions(svc, book["admin"])
    quizzes = [svc.learning.create_assignment(teacher, a, AssignmentInput("quiz", "g7:u1", title=t)) for t in ("Q1", "Q2")]
    db.save_quiz("q", "g7:u1", "en", [])
    take = lambda q, score: db.log_attempt("q", score, 5, a, book["sara"].id, q.id)  # noqa: E731
    comp = book["plan"]["Quizzes"]
    svc.gradebook.set_quizzes(teacher, *book["key"], comp, [q.id for q in quizzes])
    take(quizzes[0], 1), take(quizzes[0], 4)
    sheet = svc.gradebook.mark_list(teacher, *book["key"])
    assert comp not in row(sheet, "Sara").cells and row(sheet, "Sara").quizzes_done[comp] == 1  # one still to do
    take(quizzes[1], 5)
    cell = row(svc.gradebook.mark_list(teacher, *book["key"]), "Sara").cells[comp]
    assert (cell.score, cell.source) == (9.0, "quiz")  # best attempts: 4/5 and 5/5

    enter(svc, book, [("sara", "Quizzes", "7")])  # a typed mark wins; clearing it brings the quiz mark back
    assert row(svc.gradebook.mark_list(teacher, *book["key"]), "Sara").cells[comp].score == 7
    enter(svc, book, [("sara", "Quizzes", "")])
    assert row(svc.gradebook.mark_list(teacher, *book["key"]), "Sara").cells[comp].score == 9

    svc.gradebook.set_status(teacher, *book["key"], "submitted")
    take(quizzes[0], 5)  # too late to change the mark
    assert row(svc.gradebook.mark_list(teacher, *book["key"]), "Sara").cells[comp].score == 9
    with pytest.raises(NotFound):
        svc.gradebook.set_status(book["admin"], *book["key"], "open")
        svc.gradebook.set_quizzes(teacher, *book["key"], comp, ["nope"])


def test_submit_lock_and_reopen(svc, book):  # noqa: F811
    teacher, admin, key = book["teacher"], book["admin"], book["key"]
    enter(svc, book, [("sara", "Final", "80")])
    with pytest.raises(PermissionDenied):
        svc.gradebook.set_status(teacher, *key, "locked")
    svc.gradebook.set_status(teacher, *key, "submitted")
    with pytest.raises(Conflict, match="reopen"):
        enter(svc, book, [("sara", "Final", "90")])
    with pytest.raises(PermissionDenied):
        svc.gradebook.set_status(teacher, *key, "open")
    svc.gradebook.set_status(admin, *key, "locked")
    with pytest.raises(Conflict, match="7A"):
        svc.gradebook.set_plan(admin, key[1], "7", key[2], PLAN)
    svc.gradebook.set_status(admin, *key, "open")
    enter(svc, book, [("sara", "Final", "90")])
    actions = [e.action for e in svc.audit.recent(admin, 5)]
    assert actions == ["marks.saved", "marks.reopened", "marks.locked", "marks.submitted", "marks.saved"]


def test_results_average_only_when_complete(svc, book):  # noqa: F811
    enter(svc, book, [("sara", c, v) for c, v in (("Quizzes", "10"), ("Mid test", "50"), ("Final", "90"))])
    enter(svc, book, [("abebe", "Final", "90")])
    _, _, subjects, rows = svc.gradebook.results(book["admin"], book["7A"].id, book["term"].id)
    by_name = {r.entry.student.full_name: r for r in rows}
    assert by_name["Sara"].average == 95 and by_name["Abebe"].average is None
    assert by_name["Abebe"].totals == {subjects[0].id: 45.0}


def test_import_marks_from_an_exported_list(svc, book):  # noqa: F811
    from studyassistant.infrastructure.xlsx import read_xlsx, write_xlsx

    teacher, key = book["teacher"], book["key"]
    enter(svc, book, [("abebe", "Final", "50")])
    _, sheet = svc.gradebook.mark_list_sheet(teacher, *key)
    table = read_xlsx(write_xlsx([sheet]))
    assert table[0] == ["No.", "Name", "Sex", "Quizzes (10)", "Mid test (50)", "Final (100)", "Total (100)"]
    sara = next(r for r in table if "Sara" in r)
    sara += [""] * (7 - len(sara))
    sara[4] = "33"
    preview = svc.gradebook.import_marks(teacher, *key, table)
    assert preview.ok and preview.changes == 1 and not preview.committed
    svc.gradebook.import_marks(teacher, *key, table, commit=True)
    now = svc.gradebook.mark_list(teacher, *key)
    assert row(now, "Sara").cells[book["plan"]["Mid test"]].score == 33 and row(now, "Abebe").total == 25

    sara[1], sara[4] = "Somebody Else", "60"
    bad = svc.gradebook.import_marks(teacher, *key, [*table, ["99", "X", "", "1"]], commit=True)
    errors = " | ".join(e for r in bad.rows for e in r.errors)
    assert not bad.committed and "is Sara, not Somebody Else" in errors and "above the highest" in errors and "No student number 99" in errors
