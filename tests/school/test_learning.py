"""Per-class learning: unit visibility, assignments, progress and activity."""

import pytest

from studyassistant.application.school.academic import ec_date
from studyassistant.application.school.learning import AssignmentInput
from studyassistant.application.school.question_bank import QuestionInput
from studyassistant.application.school.setup import FirstAdmin, SchoolProfile
from studyassistant.application.school.students import Learner, RosterRow
from studyassistant.container import build_school_services
from studyassistant.db import Database
from studyassistant.domain.errors import Conflict, NotFound, PermissionDenied, ValidationFailed
from studyassistant.domain.school.entities import SchoolType
from studyassistant.domain.school.learning import CatalogSection, CatalogUnit, Exercise
from studyassistant.infrastructure.curriculum_catalog import StaticCatalog

from .conftest import PlainHasher

SETS = CatalogUnit("g7:u1", "7", 1, "Sets", (CatalogSection("g7:u1:s1.1", "1.1", "Intro"),
                                              CatalogSection("g7:u1:s1.2", "1.2", "Relations")))
INTEGERS = CatalogUnit("g7:u2", "7", 2, "Integers", (CatalogSection("g7:u2:s2.1", "2.1", "Intro"),))
SQUARES = CatalogUnit("g8:u1", "8", 1, "Squares", (CatalogSection("g8:u1:s1.1", "1.1", "Squares"),))


@pytest.fixture
def svc(engine, clock):
    return build_school_services(engine, StaticCatalog([SETS, INTEGERS, SQUARES]), clock=clock, hasher=PlainHasher())


@pytest.fixture
def school(svc):
    _, admin = svc.setup.run(SchoolProfile("Bole Primary School", SchoolType.GOVERNMENT),
                             FirstAdmin("Almaz Tesfaye", "almaz", "director-pass"))
    year = svc.academic.create_year(admin, 2019, ec_date("2019-01-01"), ec_date("2019-10-30"))
    teacher = svc.staff.create(admin, "Dawit Bekele", "dawit", "temporary1", ["teacher"])
    a = svc.academic.create_class(admin, year.id, "7", "A")
    b = svc.academic.create_class(admin, year.id, "7", "B")
    maths = svc.academic.create_subject(admin, "MATH", "Mathematics")
    svc.staff.assign(admin, teacher.id, a.id, maths.id)
    svc.students.import_roster(admin, [RosterRow(2, "1", "Abebe", "M"), RosterRow(3, "2", "Sara", "F")],
                               class_id=a.id, commit=True)
    students = [e.student for e in svc.students.class_list(admin, a.id)[1]]
    return {"admin": admin, "teacher": teacher, "7A": a, "7B": b, "abebe": students[0], "sara": students[1]}


def approve_questions(svc, admin, unit_id="g7:u1"):
    """Quiz work needs three approved questions."""
    for n in range(3):
        q = svc.question_bank.add(admin, unit_id, QuestionInput(f"What is {n} + {n}?", [str(2 * n + k) for k in range(4)], 0))
        svc.question_bank.review(admin, q.id, True)


def test_each_class_chooses_its_units(svc, school, engine):
    teacher, a, b = school["teacher"], school["7A"], school["7B"]
    Database(engine).set_unit_hidden("g7:u2", True)  # hidden school-wide

    _, units = svc.learning.class_units(teacher, a.id)
    assert [(u.unit.id, u.hidden, u.class_choice) for u in units] == [("g7:u1", False, None), ("g7:u2", True, None)]

    svc.learning.set_unit_hidden(teacher, a.id, "g7:u1", True)
    svc.learning.set_unit_hidden(teacher, a.id, "g7:u2", False)
    assert svc.learning.visible_unit_ids(a.id) == {"g7:u2", "g8:u1"}  # grade 8 stays open for revision
    assert svc.learning.visible_unit_ids(b.id) == {"g7:u1", "g8:u1"}  # 7B is not affected

    svc.learning.set_unit_hidden(teacher, a.id, "g7:u1", None)  # back to the school setting
    assert "g7:u1" in svc.learning.visible_unit_ids(a.id)
    with pytest.raises(ValidationFailed, match="grade 8"):
        svc.learning.set_unit_hidden(teacher, a.id, "g8:u1", True)
    with pytest.raises(PermissionDenied):
        svc.learning.set_unit_hidden(teacher, b.id, "g7:u1", True)  # not their class


def test_assignments_open_hidden_units_and_get_default_titles(svc, school):
    teacher, a = school["teacher"], school["7A"]
    svc.learning.set_unit_hidden(teacher, a.id, "g7:u2", True)
    work = svc.learning.create_assignment(teacher, a.id, AssignmentInput("section", "g7:u2", section_id="g7:u2:s2.1",
                                                                         due_on=ec_date("2019-02-10")))
    assert work.title == "Read 2.1 Intro"
    assert "g7:u2" in svc.learning.visible_unit_ids(a.id)
    with pytest.raises(Conflict, match="3 approved questions"):
        svc.learning.create_assignment(teacher, a.id, AssignmentInput("quiz", "g7:u1"))
    approve_questions(svc, school["admin"])
    quiz = svc.learning.create_assignment(teacher, a.id, AssignmentInput("quiz", "g7:u1"))
    assert quiz.title == "Practice quiz: Unit 1: Sets" and quiz.section_id is None

    with pytest.raises(ValidationFailed, match="not in this unit"):
        svc.learning.create_assignment(teacher, a.id, AssignmentInput("section", "g7:u1", section_id="g7:u2:s2.1"))
    with pytest.raises(ValidationFailed, match="section to read"):
        svc.learning.create_assignment(teacher, a.id, AssignmentInput("section", "g7:u1"))
    with pytest.raises(NotFound):
        svc.learning.create_assignment(teacher, a.id, AssignmentInput("quiz", "g9:u1"))

    home = svc.learning.student_home(Learner(a.id))
    assert [w.assignment.id for w in home] == [work.id, quiz.id]  # with a due date first
    assert home[0].status is None  # anonymous: no personal status
    svc.learning.archive_assignment(teacher, quiz.id)
    assert [w.assignment.id for w in svc.learning.student_home(Learner(a.id))] == [work.id]
    assert len(svc.learning.assignments(teacher, a.id, include_archived=True)) == 2


def test_progress_for_signed_in_students(svc, school, engine):
    teacher, a = school["teacher"], school["7A"]
    abebe, sara = school["abebe"], school["sara"]
    approve_questions(svc, school["admin"])
    read = svc.learning.create_assignment(teacher, a.id, AssignmentInput("section", "g7:u1", section_id="g7:u1:s1.2"))
    quiz = svc.learning.create_assignment(teacher, a.id, AssignmentInput("quiz", "g7:u1"))

    me = Learner(a.id, abebe.id)
    svc.learning.complete_section(me, "g7:u1:s1.2")
    svc.learning.complete_section(me, "g7:u1:s1.2")  # twice is fine
    db = Database(engine)
    db.save_quiz("q1", "g7:u1", "en", [])
    db.log_attempt("q1", 2, 5, class_section_id=a.id, student_id=abebe.id, assignment_id=quiz.id)
    db.log_attempt("q1", 4, 5, class_section_id=a.id, student_id=abebe.id, assignment_id=quiz.id)

    [first, second] = svc.learning.student_home(me)
    assert first.status.done and second.status.done and second.status.best_score == 4
    assert svc.learning.completed_sections(me) == {"g7:u1:s1.2"}

    progress = svc.learning.class_progress(teacher, a.id)
    assert progress.status[(abebe.id, read.id)].done
    assert not progress.status[(sara.id, read.id)].done and not progress.status[(sara.id, quiz.id)].done

    with pytest.raises(PermissionDenied, match="Sign in"):
        svc.learning.complete_section(Learner(a.id), "g7:u1:s1.1")
    with pytest.raises(NotFound):
        svc.learning.complete_section(me, "g7:u1:s9.9")
    with pytest.raises(NotFound):
        svc.learning.assignment_for(Learner(school["7B"].id), quiz.id)  # another class's work


def test_class_activity_counts_only_that_class(svc, school, engine):
    a, b = school["7A"], school["7B"]
    db = Database(engine)
    db.log_question("g7:u1", "what is a set?", "en", True, class_section_id=a.id)
    db.log_question("g7:u1", "what is a subset?", "en", False, class_section_id=a.id)
    db.log_question("g7:u1", "what is a set?", "en", True, class_section_id=b.id)
    db.log_question("g7:u1", "what is a set?", "en", True)  # no class chosen
    db.log_exercise("g7:u1", True, class_section_id=a.id)
    db.log_exercise("g7:u1", None, class_section_id=a.id)

    _, rows = svc.learning.class_activity(school["teacher"], a.id)
    sets = dict((u.id, act) for u, act in rows)["g7:u1"]
    assert (sets.questions, sets.unanswered, sets.exercises_checked, sets.exercises_correct) == (2, 1, 2, 1)
    with pytest.raises(PermissionDenied):
        svc.learning.class_activity(school["teacher"], b.id)


def test_chosen_exercises_as_work(svc, school, engine):
    teacher, a, abebe, sara = school["teacher"], school["7A"], school["abebe"], school["sara"]
    s1 = "g7:u1:s1.1"
    items = (Exercise("5 ∈ N", "1.", "Exercise 1.1", "True or false?", "tf", ("True", "False"), 3),
             Exercise("Name a set.", "2.", "Exercise 1.1"), Exercise("Name a set.", "2.", "Exercise 1.1"))
    work = svc.learning.create_assignment(teacher, a.id, AssignmentInput("exercises", "g7:u1", section_id=s1, exercises=items))
    assert work.title == "Exercise 1.1: 1.1 Intro" and len(work.exercises) == 2  # the same one twice counts once
    assert svc.learning.assignments(teacher, a.id)[0].assignment == work  # as stored

    db, (first, second) = Database(engine), work.exercise_keys
    log = lambda key, ok, who: db.log_exercise("g7:u1", ok, a.id, who.id, s1, key)  # noqa: E731
    log(first, False, abebe), log(first, True, abebe), log("other", True, abebe)
    [home] = svc.learning.student_home(Learner(a.id, abebe.id))
    assert (home.status.done, home.status.tried, home.status.right, home.status.tried_keys) == (False, 1, 1, {first})
    log(second, None, abebe)  # an answer in words cannot be marked, but it was tried
    status = svc.learning.class_progress(teacher, a.id).status
    assert status[(abebe.id, work.id)].done and status[(abebe.id, work.id)].right == 1
    assert not status[(sara.id, work.id)].done and status[(sara.id, work.id)].tried == 0

    for bad in ((), tuple(Exercise(f"Question {n}") for n in range(41))):
        with pytest.raises(ValidationFailed, match="1 to 40"):
            svc.learning.create_assignment(teacher, a.id, AssignmentInput("exercises", "g7:u1", section_id=s1, exercises=bad))
    with pytest.raises(ValidationFailed, match="options"):
        Exercise("Which one?", type="choice", options=("only",))


def test_quiz_work_never_falls_back_to_unread_questions(svc, school):
    teacher, a, b = school["teacher"], school["7A"], school["7B"]
    approve_questions(svc, school["admin"])
    svc.learning.create_assignment(teacher, a.id, AssignmentInput("quiz", "g7:u1"))
    assert not svc.learning.quiz_waits_for_teacher(Learner(a.id), "g7:u1")
    q = svc.question_bank.questions(school["admin"], "g7:u1")[1][0]
    svc.question_bank.review(school["admin"], q.id, False)
    assert svc.learning.quiz_waits_for_teacher(Learner(a.id), "g7:u1")
    assert not svc.learning.quiz_waits_for_teacher(Learner(b.id), "g7:u1")  # no quiz work: free practice
