"""Checking answers to textbook exercise questions (no answer key in the book)."""

import pytest
from fastapi.testclient import TestClient

from studyassistant.app import create_app
from studyassistant.assistant import GenerationFailed, UnitNotFound
from studyassistant.practice import check_answer

UNIT = "g7-math:u1"
OPTIONS = ["{ }", "{e}", "{f}", "{e, f}"]
QUESTION = "Which one of the following is not a proper subset of the set {e, f}?"


def choice_reply(answer: int) -> dict:
    return {"reasoning": "A proper subset is smaller.", "answer": answer, "hint": "Compare the sizes.", "explanation": "{e, f} equals the set."}


def test_choice_is_compared_with_the_models_own_answer(assistant, model):
    model.json_replies = [choice_reply(4)]
    result = check_answer(assistant, UNIT, QUESTION, options=OPTIONS, choice=3)
    assert result["correct"] is True and result["answer_index"] == 3
    assert result["checked_by"] == "model" and result["sources"]
    # The model solves the question blind: it is not told what the student chose.
    assert "Student" not in model.last_messages[-1]["content"]


def test_wrong_choice_gets_a_hint_and_the_right_option(assistant, model):
    model.json_replies = [choice_reply(4)]
    result = check_answer(assistant, UNIT, QUESTION, options=OPTIONS, choice=1)
    assert result["correct"] is False and result["answer_index"] == 3
    assert result["hint"] == "Compare the sizes."


def test_true_false_is_a_two_option_choice(assistant, model):
    model.json_replies = [choice_reply(2)]
    result = check_answer(
        assistant, UNIT, "All equivalent sets are equal sets.", options=["True", "False"], choice=1,
        context="State whether the following is true or false.",
    )
    assert result["correct"] is True
    assert "State whether" in model.last_messages[-1]["content"]


def test_typed_answer_is_not_judged_only_given_a_suggested_answer(assistant, model):
    model.json_replies = [{"reasoning": "Union has all elements.", "expected": "{1, 2, 3}", "explanation": "e"}]
    result = check_answer(assistant, UNIT, "If A = {1, 2} and B = {2, 3}, list the elements of A ∪ B.", answer="banana")
    assert result["correct"] is None and result["expected"] == "{1, 2, 3}"
    # The model never sees what the student typed, so it cannot be talked into agreeing.
    assert "banana" not in model.last_messages[-1]["content"]


def test_plain_calculation_uses_the_calculator_not_the_model(assistant, model):
    right = check_answer(assistant, UNIT, "What is 4 + (−8)?", answer="-4")
    wrong = check_answer(assistant, UNIT, "What is 4 + (−8)?", options=["-12", "-4", "4", "12"], choice=0)
    assert right["correct"] is True and right["checked_by"] == "calculator" and right["expected"] == "-4"
    assert wrong["correct"] is False and wrong["answer_index"] == 1
    assert model.calls == []


def test_missing_answer_and_bad_input(assistant, model):
    with pytest.raises(ValueError):
        check_answer(assistant, UNIT, QUESTION, options=OPTIONS, choice=None)
    with pytest.raises(ValueError):
        check_answer(assistant, UNIT, QUESTION, answer="  ")
    with pytest.raises(UnitNotFound):
        check_answer(assistant, "nope", QUESTION, answer="x")
    model.json_replies = [choice_reply(9)]
    with pytest.raises(GenerationFailed):
        check_answer(assistant, UNIT, QUESTION, options=OPTIONS, choice=0)


def test_check_endpoint(assistant, model):
    client = TestClient(create_app(assistant, status=lambda: {"running": True}))
    model.json_replies = [choice_reply(4)]
    res = client.post("/api/check", json={"unit_id": UNIT, "question": QUESTION, "options": OPTIONS, "choice": 3})
    assert res.status_code == 200 and res.json()["correct"] is True
    assert client.post("/api/check", json={"unit_id": UNIT, "question": QUESTION, "options": OPTIONS}).status_code == 422
    assert client.post("/api/check", json={"unit_id": "nope", "question": QUESTION, "answer": "x"}).status_code == 404


# ----------------------------------------------------------- teacher's answer key

from studyassistant.practice import save_answer_key  # noqa: E402


def test_answer_key_decides_a_choice_without_the_model(assistant, model):
    save_answer_key(assistant, UNIT, QUESTION, OPTIONS, answer_index=3)
    right = check_answer(assistant, UNIT, QUESTION, options=OPTIONS, choice=3)
    wrong = check_answer(assistant, UNIT, "  Which one of the following   is not a proper subset of the set {e, f}? ", options=OPTIONS, choice=0)
    assert right["correct"] is True and right["checked_by"] == "teacher"
    assert wrong["correct"] is False and wrong["answer_index"] == 3
    assert model.calls == []


def test_answer_key_for_typed_answers_matches_numbers_and_sets(assistant, model):
    save_answer_key(assistant, UNIT, "List the elements of A ∪ B.", answer="{1, 2, 3}")
    assert check_answer(assistant, UNIT, "List the elements of A ∪ B.", answer="{3,2,1}")["correct"] is True
    other = check_answer(assistant, UNIT, "List the elements of A ∪ B.", answer="one two three")
    assert other["correct"] is None and other["expected"] == "{1, 2, 3}" and other["checked_by"] == "teacher"
    save_answer_key(assistant, UNIT, "How many elements does {a, b} have?", answer="2")
    assert check_answer(assistant, UNIT, "How many elements does {a, b} have?", answer="2.0")["correct"] is True
    assert model.calls == []


def test_answer_key_can_be_removed_and_is_per_question(assistant, model):
    save_answer_key(assistant, UNIT, QUESTION, OPTIONS, answer_index=3)
    assert len(assistant.db.answer_keys(UNIT)) == 1
    save_answer_key(assistant, UNIT, QUESTION, OPTIONS)            # no answer: remove
    assert assistant.db.answer_keys(UNIT) == []
    with pytest.raises(ValueError):
        save_answer_key(assistant, UNIT, QUESTION, OPTIONS, answer_index=9)
    model.json_replies = [choice_reply(4)]
    assert check_answer(assistant, UNIT, QUESTION, options=OPTIONS, choice=3)["checked_by"] == "model"


def test_answer_key_endpoints_need_the_teacher_pin(assistant, monkeypatch):
    monkeypatch.setenv("TEACHER_PIN", "4321")
    client = TestClient(create_app(assistant, status=lambda: None))
    body = {"unit_id": UNIT, "question": QUESTION, "options": OPTIONS, "answer_index": 3}
    pin = {"X-Teacher-Pin": "4321"}
    assert client.put("/api/teacher/answer-keys", json=body).status_code == 401
    assert client.put("/api/teacher/answer-keys", json=body, headers=pin).json() == {"saved": True}
    assert client.get(f"/api/teacher/answer-keys/{UNIT}").status_code == 401
    keys = client.get(f"/api/teacher/answer-keys/{UNIT}", headers=pin).json()["keys"]
    [key] = keys
    assert key.pop("updated_at") > 0
    assert key == {"question": QUESTION, "options": OPTIONS, "answer_index": 3, "answer": None, "set_by": None}  # shared PIN: no name
    # Students get the benefit without a PIN.
    assert client.post("/api/check", json={"unit_id": UNIT, "question": QUESTION, "options": OPTIONS, "choice": 3}).json()["correct"] is True
    assert client.put("/api/teacher/answer-keys", json={**body, "answer_index": 7}, headers=pin).status_code == 422


def test_set_membership_true_false_uses_the_calculator_not_the_model(assistant, model):
    wrong = check_answer(assistant, UNIT, "0 ∈ {0.5,1.2,4,10}", options=["True", "False"], choice=0)
    right = check_answer(assistant, UNIT, "8 ∉ {1,3,5, ... }", options=["True", "False"], choice=0)
    assert wrong["correct"] is False and wrong["answer_index"] == 1 and wrong["checked_by"] == "calculator"
    assert wrong["explanation"].startswith("False:")
    assert right["correct"] is True and right["answer_index"] == 0
    assert model.calls == []


def test_a_typed_root_or_power_is_worked_out_but_not_the_question_itself(assistant, model):
    assert check_answer(assistant, UNIT, "What is 2 + 2?", answer="√16")["correct"] is True
    assert check_answer(assistant, UNIT, "What is 2 + 2?", answer="√25")["correct"] is False
    model.json_replies = [{"reasoning": "r", "expected": "25", "explanation": "e"}]
    assert check_answer(assistant, UNIT, "What is 5²?", answer="5^2")["correct"] is None
