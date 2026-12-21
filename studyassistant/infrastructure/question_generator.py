"""Adapters that write quiz questions for the question bank."""

from __future__ import annotations

from collections.abc import Callable

from ..domain.errors import ValidationFailed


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
