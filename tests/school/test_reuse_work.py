"""Class work for several classes, prepared ahead, changed and set again; and who approves questions."""

from datetime import timedelta

import pytest

from studyassistant.application.school.learning import AssignmentInput
from studyassistant.application.school.question_bank import QuestionInput
from studyassistant.application.school.students import Learner
from studyassistant.domain.errors import NotFound, PermissionDenied, ValidationFailed

from .test_api import admin_token, auth, client  # noqa: F401 (fixtures)
from .test_learning import school, svc  # noqa: F401 (fixtures)

READ = AssignmentInput("section", "g7:u1", "Read it", "g7:u1:s1.1")


def test_the_same_work_for_several_classes_is_all_or_nothing(svc, school):  # noqa: F811
    admin, a, b = school["admin"], school["7A"].id, school["7B"].id
    made = svc.learning.create_for_classes(admin, [a, b, a], READ)
    assert [x.class_section_id for x in made] == [a, b] and made[0].id != made[1].id
    with pytest.raises(PermissionDenied):                                  # the teacher does not teach 7B
        svc.learning.create_for_classes(school["teacher"], [a, b], READ)
    assert len(svc.learning.assignments(admin, a)) == 1                    # so 7A did not get it either
    with pytest.raises(ValidationFailed):
        svc.learning.create_for_classes(admin, [a, b], AssignmentInput("section", "g7:u1", section_id="g7:u1:s1.1",
                                                                       student_ids=(school["abebe"].id,)))


def test_scheduled_work_is_unseen_until_its_day(svc, school, clock):  # noqa: F811
    teacher, a, me = school["teacher"], school["7A"].id, Learner(school["7A"].id, school["abebe"].id)
    svc.my_progress.open_home(me)
    clock.t += 60
    day = clock.today() + timedelta(days=2)
    work = svc.learning.create_assignment(teacher, a, AssignmentInput("section", "g7:u1", "Later", "g7:u1:s1.1", opens_on=day))
    assert [w.assignment.opens_on for w in svc.learning.assignments(teacher, a)] == [day]     # the teacher sees it
    assert not svc.learning.student_home(me) and not svc.my_work.overview(me).todo
    assert not svc.learning.class_progress(teacher, a).assignments
    assert not [n for n in svc.my_progress.open_home(me).news if n.kind == "work"]
    with pytest.raises(NotFound):
        svc.learning.assignment_for(me, work.id)
    clock.t += 2 * 86400
    assert [w.assignment.id for w in svc.learning.student_home(me)] == [work.id]
    assert [n for n in svc.my_progress.open_home(me).news if n.kind == "work"]
    with pytest.raises(ValidationFailed):
        svc.learning.edit_assignment(teacher, work.id, "Later", "", day, day + timedelta(days=1))


def test_work_can_be_changed_reopened_and_set_again(svc, school, clock):  # noqa: F811
    teacher, admin, a, b = school["teacher"], school["admin"], school["7A"].id, school["7B"].id
    work = svc.learning.create_assignment(teacher, a, READ)
    due = clock.today() + timedelta(days=3)
    svc.learning.edit_assignment(teacher, work.id, "Read it well", "Take notes", due, None)
    [seen] = svc.learning.assignments(teacher, a)
    assert (seen.assignment.title, seen.assignment.note, seen.assignment.due_on) == ("Read it well", "Take notes", due)
    svc.learning.archive_assignment(teacher, work.id)
    assert not svc.learning.assignments(teacher, a)
    [copy] = svc.learning.copy_assignment(admin, work.id, [b])             # also from work that is done with
    assert (copy.title, copy.section_id, copy.due_on, copy.archived) == ("Read it well", "g7:u1:s1.1", None, False)
    with pytest.raises(PermissionDenied):
        svc.learning.reopen_assignment(teacher, copy.id)
    svc.learning.reopen_assignment(teacher, work.id)
    assert [w.assignment.id for w in svc.learning.assignments(teacher, a)] == [work.id]


def test_teachers_approve_questions_only_where_the_school_lets_them(svc, school):  # noqa: F811
    teacher, bank = school["teacher"], svc.question_bank
    q = bank.add(teacher, "g7:u1", QuestionInput("What is 2 + 2?", ["4", "5", "6", "7"], 0))
    assert not bank.may_approve(teacher)
    with pytest.raises(PermissionDenied):
        bank.review(teacher, q.id, True)
    svc.academic.update_school(school["admin"], {"teachers_approve_questions": True})
    assert bank.may_approve(teacher) and bank.review(teacher, q.id, True).reviewed_by == teacher.id
    lab = svc.staff.create(school["admin"], "Lab Person", "lab", "temporary1", ["lab_coordinator"])
    assert not bank.may_approve(lab)
