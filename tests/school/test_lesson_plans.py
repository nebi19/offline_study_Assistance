"""Lesson plans: the AI's draft is fitted to the period, teachers own their plans, directors read them all."""

import pytest

from studyassistant.application.school.academic import ec_date
from studyassistant.application.school.lesson_plans import PlanEdit, PlanInput
from studyassistant.container import build_school_services
from studyassistant.domain.errors import NotFound, PermissionDenied, ValidationFailed
from studyassistant.domain.school.lesson_plans import STAGES, Draft, PlanState, Step, fit_minutes, stage_minutes
from studyassistant.infrastructure.curriculum_catalog import StaticCatalog
from studyassistant.infrastructure.jobs import InlineJobQueue
from studyassistant.infrastructure.question_generator import ModelLessonPlanWriter

from .conftest import PlainHasher
from .test_learning import INTEGERS, SETS, SQUARES, school  # noqa: F401 (fixtures)

S1 = "g7:u1:s1.1"


class FakeWriter:
    def __init__(self):
        self.calls, self.fail = [], False

    def write(self, section_id, period_minutes):
        self.calls.append((section_id, period_minutes))
        if self.fail:
            raise ValidationFailed("The model is offline")
        return Draft(["Define a set", "Give examples of sets"], ["Textbook", "Chalkboard"],
                     [Step("introduction", 10, "Ask about groups of things", "Answer"),
                      Step("presentation", 40, "Explain sets with examples", "Take notes"),
                      Step("stabilization", 20, "Give exercise 1.1", "Work in pairs"),
                      Step("evaluation", 10, "Ask two questions", "Answer")],
                     ["Is {1, 2} a set?", "Name a set of colours"], "Exercise 1.1, questions 1-3")


@pytest.fixture
def writer():
    return FakeWriter()


@pytest.fixture
def svc(engine, clock, writer):
    return build_school_services(engine, StaticCatalog([SETS, INTEGERS, SQUARES]), clock=clock, hasher=PlainHasher(),
                                 jobs=InlineJobQueue(), lesson_writer=writer)


def test_stage_minutes_add_up_to_the_period():
    assert stage_minutes(40) == {"introduction": 5, "presentation": 20, "stabilization": 10, "evaluation": 5}
    assert sum(stage_minutes(45).values()) == 45
    fitted = fit_minutes([Step("presentation", 40), Step("introduction", 10), Step("nonsense", 5)], 40)
    assert [s.stage for s in fitted] == list(STAGES) and sum(s.minutes for s in fitted) == 40


def test_the_model_answer_is_cleaned_into_a_draft():
    raw = {"objectives": ["  Define   a set ", ""], "materials": ["Textbook"], "homework": "Ex 1",
           "steps": [{"stage": "Introduction", "minutes": "5", "teacher": "Ask", "students": "Answer"}, "junk"],
           "assessment": ["Q1"]}
    draft = ModelLessonPlanWriter(lambda s, m: raw).write(S1, 40)
    assert draft.objectives == ["Define a set"] and draft.steps[0].stage == "introduction" and draft.steps[0].minutes == 5


def test_a_teacher_gets_a_draft_from_the_ai_and_edits_it(svc, school, writer):
    teacher, a = school["teacher"], school["7A"].id
    plan = svc.lesson_plans.create(teacher, a, PlanInput(S1, 40, ec_date("2019-03-05")))
    assert plan.state == PlanState.WRITING and writer.calls == [(S1, 40)]
    done = svc.lesson_plans.get(teacher, plan.id)
    assert done.state == PlanState.READY and done.written_by_ai and done.title == "1.1 Intro"
    assert done.objectives == ("Define a set", "Give examples of sets") and done.planned_minutes == 40

    edited = svc.lesson_plans.update(teacher, plan.id, PlanEdit(
        "Sets: introduction", 40, done.lesson_on, ["Define a set"], [], list(done.steps), [], "Ex 1.1", "Went well"))
    assert edited.title == "Sets: introduction" and edited.notes == "Went well" and edited.written_by_ai
    with pytest.raises(ValidationFailed):
        svc.lesson_plans.update(teacher, plan.id, PlanEdit("x" * 5, 40, None, [], [], list(done.steps[:3]), [], "", ""))

    with pytest.raises(ValidationFailed, match="grade 8, not 7A"):
        svc.lesson_plans.create(teacher, a, PlanInput("g8:u1:s1.1"))
    with pytest.raises(NotFound):
        svc.lesson_plans.create(teacher, a, PlanInput("g7:u1:s9.9"))
    blank = svc.lesson_plans.create(teacher, a, PlanInput(S1, 40, use_ai=False))
    assert blank.state == PlanState.READY and len(writer.calls) == 1 and blank.planned_minutes == 40


def test_when_the_ai_fails_the_plan_says_so_and_can_be_written_again(svc, school, writer):
    teacher, a = school["teacher"], school["7A"].id
    writer.fail = True
    plan = svc.lesson_plans.create(teacher, a, PlanInput(S1))
    failed = svc.lesson_plans.get(teacher, plan.id)
    assert failed.state == PlanState.FAILED and "offline" in failed.message
    writer.fail = False
    svc.lesson_plans.rewrite(teacher, plan.id)
    assert svc.lesson_plans.get(teacher, plan.id).state == PlanState.READY


def test_plans_are_the_authors_and_the_director_reads_them_all(svc, school):
    teacher, admin, a = school["teacher"], school["admin"], school["7A"].id
    plan = svc.lesson_plans.create(teacher, a, PlanInput(S1))
    other = svc.staff.create(admin, "Hana Girma", "hana", "temporary1", ["teacher"])
    lead = svc.staff.create(admin, "Meron Assefa", "meron", "temporary1", ["academic_lead"])

    assert [p.id for p in svc.lesson_plans.list(teacher)] == [plan.id]
    assert [p.id for p in svc.lesson_plans.list(admin)] == [plan.id]
    assert [p.id for p in svc.lesson_plans.list(lead)] == [plan.id]
    assert svc.lesson_plans.list(other) == []
    with pytest.raises(NotFound):
        svc.lesson_plans.get(other, plan.id)
    with pytest.raises(PermissionDenied):
        svc.lesson_plans.delete(admin, plan.id)          # the director reads; the author changes
    svc.lesson_plans.delete(teacher, plan.id)
    assert svc.lesson_plans.list(teacher) == []
