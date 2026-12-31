"""Checking a student's answer to a textbook exercise question.

The scanned textbooks have no answer key. So the local model works the
question out from the textbook passages and we compare its answer with the
student's. A plain calculation ("What is 4 + (−8)?") is not left to the
model: the safe calculator in ``mathcheck`` decides it.

Only choices are marked right or wrong (multiple choice, true/false, or a
number the calculator can compare). A typed answer in words is not judged:
a small model accepts almost anything ("1" for "is this a set?"), so the
student is shown a suggested answer to compare with their own.

A wrong choice gets a hint first; the page shows the full answer only when
the student asks for it.

A teacher can store the right answer to a question (the "answer key").
Where a key exists it decides at once, and the model is not asked.
"""

from __future__ import annotations

import hashlib
import re

from .assistant import LANGUAGES, GenerationFailed, StudyAssistant, _language, _plain, _sources, _within_budget
from .mathcheck import asked_expression, evaluate, option_value, same, set_membership, typed_value

# Less textbook text than for a question in the Ask tab: the student waits
# for this after every exercise question.
CHECK_CONTEXT_CHARS = 1200
CHECK_MAX_TOKENS = 400
_SHORT = {"type": "string", "maxLength": 240}
_REASONING = {"type": "string", "maxLength": 300}

OPEN_SCHEMA = {
    "type": "object",
    "properties": {
        "reasoning": _REASONING,
        "expected": {"type": "string", "maxLength": 160},
        "explanation": _SHORT,
    },
    "required": ["reasoning", "expected", "explanation"],
}


def choice_schema(options: int) -> dict:
    """The model picks an option by number; it never sees the student's choice."""
    return {
        "type": "object",
        "properties": {
            "reasoning": _REASONING,
            "answer": {"type": "integer", "enum": list(range(1, options + 1))},
            "hint": _SHORT,
            "explanation": _SHORT,
        },
        "required": ["reasoning", "answer", "hint", "explanation"],
    }


def _tidy(text: str) -> str:
    return " ".join(str(text).split())


def answer_key_id(unit_id: str, question: str, options: list[str] | None) -> str:
    """One question = unit + its text + its options, so the same text elsewhere is another question."""
    parts = [unit_id, _tidy(question), *(_tidy(o) for o in options or [])]
    return hashlib.sha1("\n".join(parts).encode()).hexdigest()


def save_answer_key(
    assistant: StudyAssistant,
    unit_id: str,
    question: str,
    options: list[str] | None = None,
    answer_index: int | None = None,
    answer: str = "",
    set_by: str | None = None,
) -> dict:
    """Store (or, with no answer given, remove) the teacher's answer to a question."""
    unit = assistant.unit(unit_id, include_hidden=True)
    options = [_tidy(o) for o in options or []]
    question, answer = _tidy(question), _tidy(answer)
    key = answer_key_id(unit.id, question, options)
    if answer_index is None and not answer:
        assistant.db.delete_answer_key(key)
        return {"saved": False}
    if options and (answer_index is None or not 0 <= answer_index < len(options)):
        raise ValueError("Choose one of the options as the answer.")
    if not options and not answer:
        raise ValueError("Type the answer.")
    assistant.db.set_answer_key(key, unit.id, question, options, answer_index if options else None, None if options else answer, set_by)
    return {"saved": True}


def _same_answer(given: str, expected: str) -> bool:
    """Typed answers that mean the same: numbers by value, sets in any order, otherwise the same text."""
    a, b = typed_value(given), typed_value(expected)
    if a is not None and b is not None:
        return same(a, b)

    def normal(text: str) -> str:
        return "".join(text.lower().split()).rstrip(".")

    x, y = normal(given), normal(expected)
    if x.startswith("{") and x.endswith("}") and y.startswith("{") and y.endswith("}"):
        return sorted(x[1:-1].split(",")) == sorted(y[1:-1].split(","))
    return x == y


def _check_with_key(key: dict, answer: str, options: list[str], choice: int | None) -> dict | None:
    result = {"hint": "", "explanation": "", "answer_index": None, "expected": None, "checked_by": "teacher", "sources": []}
    if options:
        index = key["answer_index"]
        if index is None or not 0 <= index < len(options):
            return None
        result.update(correct=index == choice, answer_index=index)
    else:
        if not key["answer"]:
            return None
        # A different wording may still be right, so a mismatch is "compare", not "wrong".
        result.update(correct=True if _same_answer(answer, key["answer"]) else None, expected=key["answer"])
    return result


def check_answer(
    assistant: StudyAssistant,
    unit_id: str,
    question: str,
    answer: str = "",
    options: list[str] | None = None,
    choice: int | None = None,
    context: str = "",
    language: str = "en",
    *,
    include_hidden: bool = False,
) -> dict:
    """Is the student's answer right?

    ``options`` and ``choice`` (an index into them) are for multiple-choice
    and true/false questions; ``answer`` is for typed answers. ``context`` is
    the instruction the question belongs to ("State whether true or false").

    ``correct`` in the result is True or False for a choice, and None for a
    typed answer the calculator cannot compare (see the module docstring).
    """
    language = _language(language)
    unit = assistant.unit(unit_id, include_hidden)
    question, answer, context = question.strip(), answer.strip(), context.strip()
    options = [o.strip() for o in options or []]
    if options and (choice is None or not 0 <= choice < len(options)):
        raise ValueError("Choose one of the options first.")
    if not options and not answer:
        raise ValueError("Type an answer first.")

    key = assistant.db.answer_key(answer_key_id(unit.id, question, options))
    by_key = _check_with_key(key, answer, options, choice) if key else None
    if by_key:
        return by_key

    by_calculator = _check_membership(question, options, choice) or _check_calculation(question, answer, options, choice)
    if by_calculator:
        return by_calculator

    query = assistant.model.embed([f"{context} {question}".strip()], kind="query")[0]
    hits = _within_budget(assistant.index.search(query, unit.id, assistant.top_k), CHECK_CONTEXT_CHARS)
    model_language = assistant._model_language(language)
    messages = _messages(unit, question, options, context, hits, model_language)
    try:
        reply = _plain(
            assistant.model.chat_json(
                messages, choice_schema(len(options)) if options else OPEN_SCHEMA, max_tokens=CHECK_MAX_TOKENS
            )
        )
    except ValueError:
        raise GenerationFailed("The assistant could not check this answer. Please try again.") from None

    hint = str(reply.get("hint", "")).strip()
    explanation = str(reply.get("explanation", "")).strip()
    if model_language != language:
        hint, explanation = assistant._translate([hint, explanation], language)
    result = {
        "hint": hint,
        "explanation": explanation,
        "answer_index": None,
        "expected": None,
        "checked_by": "model",
        "sources": _sources(hits)[:2],
    }
    if options:
        index = int(reply.get("answer", 0)) - 1
        if not 0 <= index < len(options):
            raise GenerationFailed("The assistant could not check this answer. Please try again.")
        result.update(correct=index == choice, answer_index=index)
    else:
        expected = str(reply.get("expected", "")).strip()
        if not expected:
            raise GenerationFailed("The assistant could not check this answer. Please try again.")
        if model_language != language:
            expected = assistant._translate([expected], language)[0]
        result.update(correct=None, expected=expected)
    return result


def _check_membership(question: str, options: list[str], choice: int | None) -> dict | None:
    """Decide a true/false "x ∈ {…}" statement exactly, or None if this is not one."""
    if [o.lower() for o in options] != ["true", "false"]:
        return None
    found = set_membership(question)
    if not found:
        return None
    truth, why = found
    right = 0 if truth else 1
    return {
        "correct": choice == right,
        "hint": "",
        "explanation": f"{'True' if truth else 'False'}: {why}.",
        "answer_index": right,
        "expected": None,
        "checked_by": "calculator",
        "sources": [],
    }


def _check_calculation(question: str, answer: str, options: list[str], choice: int | None) -> dict | None:
    """Decide a plain calculation with the calculator, or None if this is not one."""
    expression = asked_expression(question)
    value = evaluate(expression) if expression else None
    if value is None:
        return None
    shown = f"{expression} = {_number(value)}"
    result = {"hint": "", "explanation": shown, "answer_index": None, "expected": None, "checked_by": "calculator", "sources": []}
    if options:
        values = [option_value(o) for o in options]
        matches = [i for i, v in enumerate(values) if v is not None and same(v, value)]
        if len(matches) != 1:
            return None  # no option, or several, equal the result: let the model read the question
        result.update(correct=matches[0] == choice, answer_index=matches[0])
    else:
        given = typed_value(answer)
        if given is None or _bare(answer) == _bare(expression):
            return None  # not a number, or the question written again instead of worked out
        result.update(correct=same(given, value), expected=_number(value))
    return result


def _bare(text: str) -> str:
    return re.sub(r"[\s()]", "", text.replace("²", "^2").replace("³", "^3").replace("sqrt", "√"))


def _number(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else f"{value:g}"


def _messages(unit, question: str, options: list[str], context: str, hits, language: str) -> list[dict]:
    passages = "\n\n".join(f"[Passage {i}]\n{h.chunk.text}" for i, h in enumerate(hits, 1))
    common = (
        f"You are a careful mathematics teacher for Grade {unit.grade} students in Ethiopia. "
        "Work the exercise question out yourself, using the textbook passages and correct mathematics. "
        "First write your working in 'reasoning' (1-3 short sentences). "
    )
    style = (
        "Do not mention 'passages' or option numbers. Write math with plain symbols, never LaTeX. "
        f"Write for the student in {LANGUAGES[language]}; keep numbers and math symbols as they are."
    )
    task = f"Instruction: {context}\n" if context else ""
    if options:
        listing = "\n".join(f"  {i}) {o}" for i, o in enumerate(options, 1))
        system = (
            common
            + "Then give in 'answer' the number of the one correct option. "
            "'hint' is one short sentence that points the student the right way WITHOUT giving the answer. "
            "'explanation' is one or two short sentences that say why the correct answer is correct. " + style
        )
        user = f"Textbook passages:\n{passages}\n\n{task}Question: {question}\nOptions:\n{listing}"
    else:
        system = (
            common
            + "Put the correct answer in 'expected', as short as possible. "
            "'explanation' is one or two short sentences that say why. " + style
        )
        user = f"Textbook passages:\n{passages}\n\n{task}Question: {question}"
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]
