"""The question bank: background generation, review, and instant quizzes."""

import random

import pytest

from studyassistant.application.school.academic import ec_date
from studyassistant.application.school.question_bank import QuestionInput
from studyassistant.application.school.setup import FirstAdmin, SchoolProfile
from studyassistant.container import build_school_services
from studyassistant.domain.errors import Conflict, PermissionDenied, ValidationFailed
from studyassistant.domain.school.entities import SchoolType
from studyassistant.domain.school.question_bank import BankQuestion, question_key
from studyassistant.infrastructure.curriculum_catalog import StaticCatalog
from studyassistant.infrastructure.jobs import InlineJobQueue, ThreadJobQueue

from .conftest import PlainHasher
from .test_learning import INTEGERS, SETS


def written(n: int, start: int = 0) -> list[dict]:
    return [{"question": f"What is {i} + {i}?", "options": [str(2 * i), str(2 * i + 1), str(2 * i + 2), str(2 * i + 3)],
             "answer_index": 0, "explanation": "Add.", "section_id": "g7:u1:s1.1", "checked_by": "calculator",
             "source": {"unit": "Unit 1: Sets", "section": "1.1 Intro", "page": 3, "chunk_id": "x"}}
            for i in range(start, start + n)]


class FakeGenerator:
    def __init__(self) -> None:
        self.replies: list[list[dict]] = []

    def generate(self, unit_id: str, count: int) -> list[dict]:
        return self.replies.pop(0)


@pytest.fixture
def generator():
    return FakeGenerator()


@pytest.fixture
def svc(engine, clock, generator):
    return build_school_services(engine, StaticCatalog([SETS, INTEGERS]), clock=clock, hasher=PlainHasher(),
                                 generator=generator, jobs=InlineJobQueue())


@pytest.fixture
def people(svc):
    _, admin = svc.setup.run(SchoolProfile("Bole Primary School", SchoolType.GOVERNMENT),
                             FirstAdmin("Almaz Tesfaye", "almaz", "director-pass"))
    lead = svc.staff.create(admin, "Meron Alemu", "meron", "temporary1", ["academic_lead"])
    teacher = svc.staff.create(admin, "Dawit Bekele", "dawit", "temporary1", ["teacher"])
    coordinator = svc.staff.create(admin, "Yared Tadesse", "yared", "temporary1", ["lab_coordinator"])
    return {"admin": admin, "lead": lead, "teacher": teacher, "coordinator": coordinator}


def test_questions_must_be_well_formed():
    ok = dict(id="q", unit_id="u", question="What is 2 + 2?", options=("4", "5", "6", "7"), answer_index=0)
    assert BankQuestion(**ok).key == "what is 2 + 2"
    assert question_key("What is 2+2 ?") == question_key("what is 2 + 2")
    assert question_key("What is A ∩ B?") != question_key("What is A ∪ B?")
    with pytest.raises(ValidationFailed, match="different"):
        BankQuestion(**{**ok, "options": ("4", "4 ", "6", "7")})
    with pytest.raises(ValidationFailed, match="four"):
        BankQuestion(**{**ok, "options": ("4", "5", "6")})
    with pytest.raises(ValidationFailed, match="correct"):
        BankQuestion(**{**ok, "answer_index": 4})


def test_generated_questions_wait_for_review_and_duplicates_are_skipped(svc, people, generator):
    teacher, lead = people["teacher"], people["lead"]
    generator.replies = [written(3), written(2, start=2) + [{"question": "bad"}]]
    job = svc.question_bank.generate(teacher, "g7:u1", 3)
    assert job.state == "done" and job.message == "3 new questions to review"
    job = svc.question_bank.generate(teacher, "g7:u1", 3)
    assert job.message == "1 new question to review (2 already in the bank or unusable)"

    _, drafts = svc.question_bank.questions(teacher, "g7:u1")
    assert len(drafts) == 4 and {q.status for q in drafts} == {"draft"}
    assert drafts[0].source == {"unit": "Unit 1: Sets", "section": "1.1 Intro", "page": 3}  # no internal ids
    [sets, integers] = svc.question_bank.units(teacher)
    assert sets.counts == {"draft": 4} and not sets.ready and integers.counts == {}

    # Nothing reaches students until a reviewer approves it.
    assert svc.question_bank.quiz_questions("g7:u1") is None
    with pytest.raises(PermissionDenied):
        svc.question_bank.review(teacher, drafts[0].id, True)
    for q in drafts[:3]:
        svc.question_bank.review(lead, q.id, True)
    svc.question_bank.review(lead, drafts[3].id, False)
    assert svc.question_bank.units(lead)[0].counts == {"approved": 3, "rejected": 1}
    assert svc.question_bank.approved_count("g7:u1") == 3

    quiz = svc.question_bank.quiz_questions("g7:u1", rng=random.Random(1))
    assert len(quiz) == 3
    for item in quiz:  # options are shuffled but the key follows the right answer
        original = next(q for q in drafts if q.id == item["bank_id"])
        assert item["options"][item["answer_index"]] == original.options[original.answer_index]


def test_teachers_write_drafts_and_only_reviewers_change_approved_questions(svc, people):
    teacher, lead, coordinator = people["teacher"], people["lead"], people["coordinator"]
    data = QuestionInput("Which set is empty?", ["{}", "{0}", "{1}", "{2}"], 0, "No elements.", "g7:u1:s1.2")
    q = svc.question_bank.add(teacher, "g7:u1", data)
    assert q.checked_by == "teacher" and q.created_by == teacher.id and q.source["section"] == "1.2 Relations"
    with pytest.raises(Conflict):
        svc.question_bank.add(teacher, "g7:u1", QuestionInput("which set is EMPTY", ["a", "b", "c", "d"], 1))
    with pytest.raises(ValidationFailed, match="not in this unit"):
        svc.question_bank.add(teacher, "g7:u1", QuestionInput("A new question?", ["a", "b", "c", "d"], 1, "", "g7:u2:s2.1"))
    with pytest.raises(PermissionDenied):
        svc.question_bank.units(coordinator)

    q = svc.question_bank.edit(teacher, q.id, QuestionInput("Which set has no elements?", data.options, 0))
    assert q.question == "Which set has no elements?" and q.section_id == "g7:u1:s1.2"
    svc.question_bank.review(lead, q.id, True)
    with pytest.raises(PermissionDenied, match="academic lead"):
        svc.question_bank.edit(teacher, q.id, QuestionInput("Which set is empty now?", data.options, 0))
    q = svc.question_bank.edit(lead, q.id, QuestionInput("Which set has no elements?", data.options, 0, "Fixed."))
    assert q.status == "approved" and q.explanation == "Fixed."


def test_generation_failures_are_reported_on_the_job(svc, people):
    class Offline:
        def generate(self, unit_id, count):
            raise ValidationFailed("The AI model is not available")

    from dataclasses import replace

    from studyassistant.application.school.question_bank import QuestionBankService

    bank = QuestionBankService(replace(svc.question_bank.ctx, generator=Offline()))
    job = bank.generate(people["teacher"], "g7:u1")
    assert job.state == "failed" and "not available" in job.message
    with pytest.raises(ValidationFailed):
        bank.generate(people["teacher"], "g7:u1", 50)


def test_background_queue_runs_jobs_in_order_and_survives_errors():
    jobs = ThreadJobQueue()
    done: list[int] = []
    jobs.submit("t", "a", lambda: done.append(1) or "one")
    jobs.submit("t", "b", lambda: 1 / 0)
    jobs.submit("t", "c", lambda: done.append(3) or "three")
    jobs.wait()
    states = {j.target: (j.state, j.message) for j in jobs.jobs()}
    assert done == [1, 3]
    assert states == {"a": ("done", "one"), "b": ("failed", "division by zero"), "c": ("done", "three")}


def test_questions_are_written_ahead_while_nobody_is_there(svc, people, generator, clock):
    admin, bank, quiet = people["admin"], svc.question_bank, 31 * 60
    generator.replies = [written(3)]
    assert bank.write_ahead(quiet) is None  # no classes yet
    year = svc.academic.create_year(admin, 2019, ec_date("2019-01-01"), ec_date("2019-10-30"))
    svc.academic.create_class(admin, year.id, "7", "A")
    assert bank.write_ahead(60) is None  # somebody was here a minute ago

    assert bank.write_ahead(quiet).target == "g7:u1"
    generator.replies = [[]]
    assert bank.write_ahead(quiet).target == "g7:u2"  # now the unit with fewer questions
    generator.replies = [written(7, start=3)]
    assert bank.write_ahead(quiet).target == "g7:u1"  # u2 brought nothing: not again today
    assert bank.write_ahead(quiet) is None  # u1 has its stock of ten
    assert {q.status for q in bank.questions(admin, "g7:u1")[1]} == {"draft"}  # a person still decides

    clock.t += 25 * 3600
    with pytest.raises(PermissionDenied):
        bank.set_write_ahead(people["teacher"], False)
    bank.set_write_ahead(people["lead"], False)
    assert bank.write_ahead(quiet) is None
    bank.set_write_ahead(people["lead"], True)
    generator.replies = [written(1)]
    assert bank.write_ahead(quiet).target == "g7:u2"


def test_question_packs_carry_approved_questions_to_another_school(svc, people, clock):
    from studyassistant.domain.school.question_bank import QuestionStatus
    from studyassistant.infrastructure.db.engine import SQLiteEngine

    lead, teacher = people["lead"], people["teacher"]
    for n in range(3):
        q = svc.question_bank.add(teacher, "g7:u1", QuestionInput(f"What is {n} + {n}?", [str(2 * n + k) for k in range(4)], 0,
                                                                  section_id="g7:u1:s1.1"))
        if n < 2:
            svc.question_bank.review(lead, q.id, True)
    pack = svc.question_bank.export_pack(teacher)
    assert [q["question"] for q in pack["questions"]] == ["What is 0 + 0?", "What is 1 + 1?"]   # approved only
    assert "created_by" not in pack["questions"][0] and pack["questions"][0]["section_id"] == "g7:u1:s1.1"
    pack["questions"].append({**pack["questions"][0], "unit_id": "g12:u9"})                     # a unit not on this computer
    pack["questions"].append({**pack["questions"][0], "question": "Broken?", "options": ["1", "1", "2", "3"]})

    other = build_school_services(SQLiteEngine(":memory:"), StaticCatalog([SETS, INTEGERS]), clock=clock, hasher=PlainHasher())
    _, admin = other.setup.run(SchoolProfile("Kality School", SchoolType.GOVERNMENT), FirstAdmin("Admin", "admin", "admin-pass1"))
    their_teacher = other.staff.create(admin, "Teacher", "teacher", "temporary1", ["teacher"])
    with pytest.raises(PermissionDenied):
        other.question_bank.import_pack(their_teacher, pack, approve=True)       # only reviewers approve
    report = other.question_bank.import_pack(their_teacher, pack)
    assert (report.added, report.duplicates, report.unknown_units, report.unusable) == (2, 0, 1, 1)
    assert {q.status for q in other.question_bank.questions(admin, "g7:u1")[1]} == {QuestionStatus.DRAFT}
    again = other.question_bank.import_pack(admin, pack, approve=True)
    assert (again.added, again.duplicates) == (0, 2)
    with pytest.raises(ValidationFailed, match="not a question pack"):
        other.question_bank.import_pack(admin, {"questions": []})
