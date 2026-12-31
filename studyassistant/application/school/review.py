"""Smart review for a signed-in student (the rules are in domain/school/review.py).

Cards are brought up to date from the recorded answers each time the student
opens the review, so everything they answer anywhere in the app counts.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date

from ...domain.errors import Conflict, NotFound, PermissionDenied, ValidationFailed
from ...domain.school.contests import Phase, option_order
from ...domain.school.learning import CatalogUnit
from ...domain.school.review import Answered, Card, CardKind, question_key, todays_set
from .context import SchoolContext
from .learning import LearningService
from .students import Learner


@dataclass(frozen=True)
class ReviewItem:
    card: Card
    unit: CatalogUnit
    order: list[int]        # the options as shown; empty for an exercise


@dataclass(frozen=True)
class Review:
    items: list[ReviewItem]  # today's set
    due: int                 # all that are due, also those beyond today's set
    later: int
    learned: int


@dataclass(frozen=True)
class ReviewResult:
    correct: bool
    right: int               # place among the options as shown
    explanation: str
    card: Card               # with its next day


class ReviewService:
    def __init__(self, ctx: SchoolContext, learning: LearningService) -> None:
        self.ctx = ctx
        self.learning = learning

    def today(self, learner: Learner | None) -> Review:
        student_id = _student(learner)
        units = self._units(learner)
        with self.ctx.tx.transaction():
            cards = [c for c in self._up_to_date(student_id) if c.unit_id in units]
        today = self.ctx.clock.today()
        return Review([ReviewItem(c, units[c.unit_id], _order(c)) for c in todays_set(cards, today)],
                      sum(c.is_due(today) for c in cards), sum(not c.learned and not c.is_due(today) for c in cards),
                      sum(c.learned for c in cards))

    def answer(self, learner: Learner | None, card_id: str, choice: int) -> ReviewResult:
        """Answer a question with options. Exercises are answered like in the lesson and picked up from there."""
        student_id = _student(learner)
        with self.ctx.tx.transaction():
            card = next((c for c in self.ctx.reviews.cards(student_id) if c.id == card_id), None)
            if card is None or card.kind != CardKind.QUESTION or card.unit_id not in self._units(learner):
                raise NotFound("Question not found")
            today = self.ctx.clock.today()
            if not card.is_due(today):
                raise Conflict("You have already answered this one today")
            order = _order(card)
            if not 0 <= choice < len(order):
                raise ValidationFailed("Choose one of the options")
            right = order.index(card.content["answer_index"])
            changed = card.after(choice == right, today, self.ctx.clock.now())
            self.ctx.reviews.save(changed)
        return ReviewResult(choice == right, right, card.content.get("explanation") or "", changed)

    # -------------------------------------------------------------- helpers

    def _units(self, learner: Learner) -> dict[str, CatalogUnit]:
        visible = self.learning.visible_unit_ids(learner.class_section_id)
        return {u.id: u for u in self.ctx.catalog.units() if u.id in visible}

    def _up_to_date(self, student_id: str) -> list[Card]:
        cards = {(c.kind, c.key): c for c in self.ctx.reviews.cards(student_id)}
        changed: set[tuple[CardKind, str]] = set()
        for a in sorted([*self.ctx.reviews.answered(student_id), *self._contest_answers(student_id)], key=lambda a: a.at):
            k, day = (a.kind, a.key), date.fromtimestamp(a.at)
            card = cards.get(k)
            if card is None:
                if a.correct or not a.content:
                    continue                # never missed: nothing to review
                card = Card(self.ctx.ids.new_id(), student_id, a.kind, a.key, a.unit_id, a.section_id, a.content, 0, day, 0.0)
            elif a.at <= card.answered_at:
                continue                    # taken into account before
            cards[k] = card.after(a.correct, day, a.at)
            changed.add(k)
        for k in changed:
            self.ctx.reviews.save(cards[k])
        return list(cards.values())

    def _contest_answers(self, student_id: str) -> Iterator[Answered]:
        """Once a contest has ended: before, a card would tell which answers were wrong."""
        now, seen = self.ctx.clock.now(), {row[0] for row in self.ctx.contests.official_answers([student_id])}
        for contest_id in seen:
            contest = self.ctx.contests.get(contest_id)
            if contest is None or contest.phase(now) != Phase.ENDED:
                continue
            for s in self.ctx.contests.submissions(contest_id, student_id):
                if s.practice or not 0 <= s.problem_no < len(contest.problems):
                    continue
                p = contest.problems[s.problem_no]
                yield Answered(CardKind.QUESTION, question_key(p.question, p.options), p.unit_id, None, s.correct, contest.ends_at,
                               {"question": p.question, "options": list(p.options), "answer_index": p.answer_index,
                                "explanation": p.explanation})


def _order(card: Card) -> list[int]:
    return option_order(card.id, card.student_id, card.step, len(card.content["options"])) if card.kind == CardKind.QUESTION else []


def _student(learner: Learner | None) -> str:
    if learner is None or not learner.student_id:
        raise PermissionDenied("Sign in to review what you missed")
    return learner.student_id
