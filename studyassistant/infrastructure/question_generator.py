"""Adapters that write quiz questions for the question bank."""

from __future__ import annotations

from collections.abc import Callable

from ..domain.errors import ValidationFailed
from ..domain.school.lesson_plans import Draft, Step


class ModelQuestionGenerator:
    """Uses the study assistant's quiz writer (local AI model, answers checked).

    ``write`` is ``StudyAssistant.generate_questions``; it is passed in so this
    layer does not depend on the legacy module.
    """

    def __init__(self, write: Callable[[str, int], list[dict]]) -> None:
        self._write = write

    def generate(self, unit_id: str, count: int) -> list[dict]:
        try:
            return self._write(unit_id, count)
        except (KeyError, LookupError) as exc:
            raise ValidationFailed("That unit has no textbook text to write questions from") from exc
        except RuntimeError as exc:  # GenerationFailed, model offline
            raise ValidationFailed(str(exc) or "The AI model could not write questions just now") from exc


class NoGenerator:
    """Used when no AI model is configured: teachers can still write questions."""

    def generate(self, unit_id: str, count: int) -> list[dict]:
        raise ValidationFailed("The AI model is not available; write questions by hand instead")


class ModelLessonPlanWriter:
    """Uses the study assistant's lesson-plan writer (local AI model).

    ``write`` is ``StudyAssistant.write_lesson_plan``; the raw answer is
    cleaned here into a ``Draft`` (strings trimmed, unknown stages dropped).
    """

    def __init__(self, write: Callable[[str, int], dict]) -> None:
        self._write = write

    def write(self, section_id: str, period_minutes: int) -> Draft:
        try:
            raw = self._write(section_id, period_minutes)
        except (KeyError, LookupError) as exc:
            raise ValidationFailed("That section has no textbook text to plan from") from exc
        except RuntimeError as exc:  # GenerationFailed, model offline
            raise ValidationFailed(str(exc) or "The AI model could not write the plan just now") from exc
        text = lambda v, n: " ".join(str(v or "").split())[:n]  # noqa: E731
        items = lambda v: [t for t in (text(x, 400) for x in (v or [])[:6]) if t]  # noqa: E731
        steps = [Step(str(s.get("stage", "")).lower(), int(s.get("minutes") or 0), text(s.get("teacher"), 2000), text(s.get("students"), 2000))
                 for s in (raw.get("steps") or []) if isinstance(s, dict)]
        return Draft(items(raw.get("objectives")), items(raw.get("materials")), steps, items(raw.get("assessment")),
                     text(raw.get("homework"), 2000))


class NoLessonPlanWriter:
    """Used when no AI model is configured: teachers fill in the empty plan themselves."""

    def write(self, section_id: str, period_minutes: int) -> Draft:
        raise ValidationFailed("The AI model is not available; fill in the plan yourself")
