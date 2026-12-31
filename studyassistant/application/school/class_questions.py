"""Questions for the teacher (see domain/school/class_questions.py).

A signed-in student asks about a lesson; a teacher of that class answers one
question, or several similar ones with one text. The class reads the answers
the teacher gave to the whole class, never who asked. The activity log says
that something was answered or removed, never what was written.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, replace

from ...domain.errors import Conflict, NotFound, PermissionDenied, ValidationFailed
from ...domain.school.class_questions import (
    MAX_TOGETHER,
    MAX_WAITING,
    Answer,
    AnsweredTogether,
    ClassQuestion,
    by_answer,
)
from ...domain.school.entities import ClassSection, Staff
from ...domain.school.learning import CatalogSection, CatalogUnit
from ...domain.school.roles import Permission
from .context import SchoolContext, require
from .learning import LearningService
from .students import Learner

HOME_SHOWN = 5          # answers on the student's home card; the rest are beside the box in each lesson


@dataclass(frozen=True)
class Lesson:
    """The part of the book a question is about."""

    unit: CatalogUnit | None            # None: no longer in the textbooks on this computer
    section: CatalogSection | None


@dataclass(frozen=True)
class Inbox:
    section: ClassSection
    waiting: list[list[ClassQuestion]]          # by lesson; the lesson waiting longest first
    answered: list[AnsweredTogether]
    names: dict[str, str]                       # of the students who asked
    teachers: dict[str, str]                    # who answered


@dataclass(frozen=True)
class MyQuestions:
    waiting: list[ClassQuestion]
    answered: list[AnsweredTogether]            # answers to my questions
    from_class: list[AnsweredTogether]          # answers to classmates' questions


class ClassQuestionService:
    def __init__(self, ctx: SchoolContext, learning: LearningService) -> None:
        self.ctx = ctx
        self.learning = learning

    # ------------------------------------------------------------- student

    def ask(self, learner: Learner | None, unit_id: str, section_id: str | None, text: str) -> ClassQuestion:
        student_id, class_id = self._student(learner)
        lesson = self.lesson(unit_id, section_id)
        if unit_id not in self.learning.visible_unit_ids(class_id) or (section_id and lesson.section is None):
            raise NotFound("Lesson not found")
        question = ClassQuestion(self.ctx.ids.new_id(), class_id, student_id, unit_id, section_id, text, self.ctx.clock.now())
        with self.ctx.tx.transaction():
            waiting = [q for q in self._asked_by(student_id, class_id) if q.answer is None]
            if len(waiting) >= MAX_WAITING:
                raise Conflict(f"You have {MAX_WAITING} questions waiting. Wait for an answer, or delete one of them.")
            self.ctx.class_questions.add(question)
        return question

    def take_back(self, learner: Learner | None, question_id: str) -> None:
        """A student deletes their own question while it waits."""
        student_id, _ = self._student(learner)
        with self.ctx.tx.transaction():
            q = self.ctx.class_questions.get(question_id)
            if q is None or q.student_id != student_id:
                raise NotFound("Question not found")
            if q.answer:
                raise Conflict("Your teacher has already answered this question")
            self.ctx.class_questions.delete(q.id)

    def mine(self, learner: Learner | None) -> MyQuestions:
        """For the student's home page: their questions, and the class's newest answers."""
        student_id, class_id = self._student(learner)
        readable = self._readable(student_id, class_id)
        waiting = [q for q in self._asked_by(student_id, class_id) if q.answer is None]
        return MyQuestions(waiting, [a for a in readable if a.asked_by(student_id)][:HOME_SHOWN],
                           [a for a in readable if not a.asked_by(student_id)][:HOME_SHOWN])

    def answered_about(self, learner: Learner | None, unit_id: str, section_id: str | None) -> list[AnsweredTogether]:
        """What the student can read before asking: answers about this section, or the whole unit without one."""
        student_id, class_id = self._student(learner)
        return [a for a in self._readable(student_id, class_id)
                if any(q.unit_id == unit_id and (section_id is None or q.section_id == section_id) for q in a.questions)]

    # ------------------------------------------------------------- teacher

    def inbox(self, actor: Staff, class_id: str) -> Inbox:
        section = self.ctx.require_class(actor, Permission.UNITS_MANAGE, class_id)
        questions = self.ctx.class_questions.list(section.id)
        lessons: dict[tuple[str, str | None], list[ClassQuestion]] = defaultdict(list)
        for q in questions:                 # oldest first, so lessons come in that order too
            if q.answer is None:
                lessons[(q.unit_id, q.section_id)].append(q)
        names = {i: s.full_name for i in {q.student_id for q in questions} if i and (s := self.ctx.students.get(i))}
        teachers = {i: s.full_name for i in {q.answer.answered_by for q in questions if q.answer}
                    if i and (s := self.ctx.staff.get(i))}
        return Inbox(section, list(lessons.values()), by_answer(questions), names, teachers)

    def waiting(self, actor: Staff) -> list[tuple[ClassSection, int]]:
        """The actor's classes and own groups that have questions waiting, and how many."""
        require(actor, Permission.UNITS_MANAGE)
        year = next((y for y in self.ctx.years.list() if y.is_current), None)
        if year is None:
            return []
        visible = self.ctx.visible_class_ids(actor, year.id)
        classes = [c for c in self.ctx.classes.list(year.id) if visible is None or c.id in visible]
        classes += self.ctx.classes.groups(year.id, owner_staff_id=actor.id)
        counts = self.ctx.class_questions.waiting_counts([c.id for c in classes])
        return [(c, counts[c.id]) for c in classes if c.id in counts]

    def answer(self, actor: Staff, question_ids: list[str], text: str, whole_class: bool) -> Answer:
        """Answer one waiting question, or several of one class with the same text."""
        require(actor, Permission.UNITS_MANAGE)
        ids = list(dict.fromkeys(question_ids))
        if not 1 <= len(ids) <= MAX_TOGETHER:
            raise ValidationFailed(f"Choose 1-{MAX_TOGETHER} questions")
        answer = Answer(self.ctx.ids.new_id(), text, whole_class, actor.id, self.ctx.clock.now())
        with self.ctx.tx.transaction():
            questions = [self._managed(actor, i) for i in ids]
            if len({q.class_section_id for q in questions}) > 1:
                raise ValidationFailed("Answer the questions of one class at a time")
            if any(q.answer for q in questions):
                raise Conflict("One of these questions has already been answered. Open the page again.")
            for q in questions:
                self.ctx.class_questions.give_answer(q.id, answer)
            self.ctx.log(actor, "class_question.answered", "class_question", ids[0], whole_class=whole_class,
                         class_section_id=questions[0].class_section_id, questions=len(ids))
        return answer

    def edit_answer(self, actor: Staff, question_id: str, text: str, whole_class: bool) -> Answer:
        """Change the answer of a question, and of those answered together with it."""
        with self.ctx.tx.transaction():
            q = self._managed(actor, question_id)
            if q.answer is None:
                raise Conflict("This question has no answer yet")
            answer = replace(q.answer, text=text, whole_class=whole_class)
            self.ctx.class_questions.edit_answer(answer)
            self.ctx.log(actor, "class_question.answer_edited", "class_question", q.id, whole_class=whole_class,
                         class_section_id=q.class_section_id)
        return answer

    def remove(self, actor: Staff, question_id: str) -> None:
        """Delete an unsuitable question. The log keeps that it was removed, not what it said."""
        with self.ctx.tx.transaction():
            q = self._managed(actor, question_id)
            self.ctx.class_questions.delete(q.id)
            self.ctx.log(actor, "class_question.removed", "class_question", q.id, class_section_id=q.class_section_id)

    # --------------------------------------------------------------- helpers

    def lesson(self, unit_id: str, section_id: str | None) -> Lesson:
        unit = self.ctx.catalog.unit(unit_id)
        return Lesson(unit, unit.section(section_id) if unit and section_id else None)

    @staticmethod
    def _student(learner: Learner | None) -> tuple[str, str]:
        if learner is None or not learner.student_id:
            raise PermissionDenied("Sign in to ask your teacher")
        return learner.student_id, learner.class_section_id

    def _asked_by(self, student_id: str, class_id: str) -> list[ClassQuestion]:
        return [q for q in self.ctx.class_questions.list(class_id) if q.student_id == student_id]

    def _readable(self, student_id: str, class_id: str) -> list[AnsweredTogether]:
        """Answers this student may read: those for the whole class, and those to their own questions.

        In an answer given only to those who asked, a student finds only their own question.
        """
        return by_answer([q for q in self.ctx.class_questions.list(class_id)
                          if q.answer and (q.answer.whole_class or q.student_id == student_id)])

    def _managed(self, actor: Staff, question_id: str) -> ClassQuestion:
        require(actor, Permission.UNITS_MANAGE)
        q = self.ctx.class_questions.get(question_id)
        if q is None:
            raise NotFound("Question not found")
        self.ctx.require_class(actor, Permission.UNITS_MANAGE, q.class_section_id)
        return q
