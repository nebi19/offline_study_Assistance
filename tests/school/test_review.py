"""Smart review: missed questions come back after some days, mixed, until they are known."""

import json
from datetime import date, timedelta

import pytest

from studyassistant.application.school.students import Learner
from studyassistant.domain.errors import Conflict, NotFound, PermissionDenied
from studyassistant.domain.school.learning import Exercise
from studyassistant.domain.school.review import Card, CardKind, question_key, todays_set

from .test_api import admin_token, auth, client, student_session  # noqa: F401 (fixtures)
from .test_learning import school, svc  # noqa: F401 (fixtures)
from .test_my_work import DAY, QUESTIONS, SUM, abebe, db, do_exercise, take_quiz  # noqa: F401 (fixtures)

TODAY = date(2027, 1, 20)


def card(n=0, unit="u1", due=TODAY, step=0):
    return Card(f"c{n}", "s", CardKind.QUESTION, f"k{n}", unit, None, {}, step, due, 0.0)


def test_a_card_waits_longer_each_time_and_starts_again_when_wrong():
    c = card()
    c = c.after(True, TODAY, 1)
    assert (c.step, c.due_on) == (1, TODAY + timedelta(days=3))
    assert c.after(True, TODAY, 2).due_on == c.due_on                  # right again at once: no credit
    c = c.after(True, c.due_on, 3)
    assert c.due_on == TODAY + timedelta(days=10)
    assert c.after(True, c.due_on, 4).learned
    assert c.after(False, TODAY, 5).step == 0 and c.after(False, TODAY, 5).due_on == TODAY + timedelta(days=1)


def test_todays_set_takes_the_units_in_turn():
    cards = [card(n, "u1", TODAY - timedelta(days=9 - n)) for n in range(4)] + [card(8, "u2"), card(9, "u2", TODAY + timedelta(days=1))]
    assert [c.id for c in todays_set(cards, TODAY)] == ["c0", "c8", "c1", "c2", "c3"]
    assert len(todays_set(cards, TODAY, 2)) == 2


def test_the_order_of_the_options_does_not_make_another_question():
    assert question_key("What?", ["a", "b"]) == question_key("What? ", ["b", "a"]) != question_key("What?", ["a", "c"])


def test_missed_quiz_questions_and_exercises_come_back_until_learned(svc, school, clock, db):  # noqa: F811
    me = abebe(school)
    take_quiz(db, me, [0, 0, None])                                # the second is wrong, the third left empty
    db.log_exercise("g7:u1", False, me.class_section_id, me.student_id, "g7:u1:s1.1", SUM.key("g7:u1:s1.1"),
                    exercise_json=json.dumps({"question": SUM.question, "type": "open"}), checked_by="calculator")
    do_exercise(db, me, Exercise("What is 9 × 9?"), "80", False, checked_by="model")      # only the AI says so: not kept
    assert (svc.review.today(me).due, svc.review.today(me).later) == (0, 3)              # not at once

    clock.t += DAY
    seen = svc.review.today(me)
    assert seen.due == 3 and {i.card.kind for i in seen.items} == {CardKind.QUESTION, CardKind.EXERCISE}
    [first, second] = [i for i in seen.items if i.card.kind == CardKind.QUESTION]
    right = first.order.index(first.card.content["answer_index"])
    assert svc.review.answer(me, first.card.id, right).correct
    wrong = svc.review.answer(me, second.card.id, (second.order.index(second.card.content["answer_index"]) + 1) % 4)
    assert not wrong.correct and wrong.explanation
    with pytest.raises(Conflict):
        svc.review.answer(me, first.card.id, right)
    do_exercise(db, me)                                                 # right, in the lesson: counted from there
    assert (svc.review.today(me).due, svc.review.today(me).later) == (0, 3)
    clock.t += DAY
    assert [i.card.id for i in svc.review.today(me).items] == [second.card.id]
    for days in (2, 7):
        clock.t += days * DAY
        item = next(i for i in svc.review.today(me).items if i.card.id == first.card.id)
        svc.review.answer(me, item.card.id, item.order.index(item.card.content["answer_index"]))
    assert svc.review.today(me).learned == 1

    svc.learning.set_unit_hidden(school["teacher"], school["7A"].id, "g7:u1", True)
    assert not svc.review.today(me).items                               # nothing from a unit the class cannot open


def test_a_card_is_private_to_its_student(svc, school, clock, db):  # noqa: F811
    me = abebe(school)
    take_quiz(db, me, [1, 1, 2])
    clock.t += DAY
    [item] = svc.review.today(me).items
    sara = Learner(school["7A"].id, school["sara"].id)
    assert not svc.review.today(sara).items
    with pytest.raises(NotFound):
        svc.review.answer(sara, item.card.id, 0)
    with pytest.raises(PermissionDenied):
        svc.review.today(Learner(school["7A"].id, None))


def test_old_cards_and_a_removed_students_cards_are_deleted(svc, school, clock, db, engine):  # noqa: F811
    from studyassistant.infrastructure.school.system import SqlPrivacyRepository
    me = abebe(school)
    take_quiz(db, me, [1, 1, 2])
    svc.review.today(me)
    count = lambda: engine.fetch_one("SELECT COUNT(*) FROM review_cards")[0]  # noqa: E731
    assert count() == 1
    SqlPrivacyRepository(engine).forget_activity_before(clock.now() + 1)
    assert count() == 0 and not svc.review.today(me).later              # and they are not made again
