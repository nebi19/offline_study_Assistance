"""Class contests: teachers set and watch them; signed-in students take them.

Times go out as seconds since the epoch together with the server's ``now``,
so pages count down from the server's clock, not the device's (school
phones and tablets are often set wrong).
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field

from ...application.school.contests import Board, ContestInput, StudentView
from ...application.school.students import Learner
from ...container import SchoolServices
from ...domain.errors import ValidationFailed
from ...domain.school.contests import Contest, Phase, Standing
from ...domain.school.entities import Staff
from ..dependencies import current_learner, current_staff, services

router = APIRouter(prefix="/api/school/contests", tags=["contests"])
student_router = APIRouter(prefix="/api/student/contests", tags=["contests"])

NO_STORE = {"Cache-Control": "no-store"}


class ContestIn(BaseModel):
    title: str = Field(min_length=3, max_length=80)
    class_ids: list[str] = Field(min_length=1, max_length=12)
    question_ids: list[str] = Field(min_length=3, max_length=40)
    duration_minutes: int = Field(ge=5, le=180)
    exam_mode: bool = True
    starts_in_minutes: int | None = Field(default=None, ge=0, le=60 * 24 * 14)
    start_day: int = Field(default=0, ge=0, le=14)        # with start_time: 0 today, 1 tomorrow …
    start_time: str = Field(default="", max_length=5)     # "HH:MM", the school's clock


class AnswerIn(BaseModel):
    problem: int = Field(ge=0, le=59)
    choice: int = Field(ge=0, le=9)          # the position as shown to this student
    practice: bool = False                   # after the end: never changes the result


def starts_at(body: ContestIn | BaseModel, now: float) -> float:
    """From ``starts_in_minutes``, or ``start_day`` and ``start_time``, of a contest or mock exam form."""
    if body.starts_in_minutes is not None:
        return now + body.starts_in_minutes * 60
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", body.start_time.strip())
    if not m or int(m[1]) > 23 or int(m[2]) > 59:
        raise ValidationFailed("Give the start as a time like 09:30, or in how many minutes")
    day = datetime.fromtimestamp(now).date() + timedelta(days=body.start_day)
    return datetime(day.year, day.month, day.day, int(m[1]), int(m[2])).timestamp()


def contest_out(c: Contest, phase: Phase, now: float) -> dict:
    return {
        "id": c.id, "title": c.title, "kind": c.kind, "phase": phase, "exam_mode": c.exam_mode,
        "starts_at": c.starts_at, "ends_at": c.ends_at, "duration_minutes": c.duration_minutes,
        "problems": len(c.problems), "class_ids": list(c.class_ids), "created_by": c.created_by,
        "ended_early": c.ended_early_at is not None, "now": now,
    }


def standing_out(s: Standing) -> dict:
    return {"rank": s.rank, "student_id": s.entrant.student_id, "name": s.entrant.name, "class": s.entrant.class_label,
            "solved": s.solved, "answered": s.answered, "penalty_minutes": s.penalty_minutes,
            "solved_problems": sorted(s.solved_problems), "wrong_problems": sorted(s.wrong_problems)}


def board_out(b: Board, now: float) -> dict:
    c = b.contest
    finished_at = {sid: e.finished_at for sid, e in b.entries.items()}
    return {
        **contest_out(c, b.phase, now),
        "classes": [{"id": cid, "label": b.class_labels.get(cid, "")} for cid in c.class_ids],
        "students": len(b.standings) + len(b.not_started),
        "not_started": [{"student_id": e.student_id, "name": e.name, "class": e.class_label} for e in b.not_started],
        "standings": [{**standing_out(s), "finished_at": finished_at.get(s.entrant.student_id)} for s in b.standings],
        "can_manage": b.can_manage,
        "problem_list": [
            {"number": n + 1, "question": p.question, "options": list(p.options), "answer_index": p.answer_index,
             "explanation": p.explanation, "unit_id": p.unit_id, "answered": st.answered, "correct": st.correct,
             "percent": st.percent, "common_wrong": st.common_wrong, "common_wrong_count": st.common_wrong_count}
            for n, (p, st) in enumerate(zip(c.problems, b.problems))
        ],
    }


def student_view_out(v: StudentView, now: float) -> dict:
    c, ended = v.contest, v.phase == Phase.ENDED
    finished = v.entry is not None and v.entry.finished_at is not None
    problems = []
    if ended or (v.phase == Phase.RUNNING and not finished):          # handed in: nothing to see until the end
        for n, p in enumerate(c.problems):
            order = v.options(n)
            shown = {original: pos for pos, original in enumerate(order)}
            mine, practice = v.answers.get(n), v.practice.get(n)
            item = {"number": n + 1, "question": p.question, "options": [p.options[i] for i in order],
                    "answered": shown[mine.choice] if mine else None}
            if ended:
                item.update(correct=mine.correct if mine else None, right=shown[p.answer_index],
                            explanation=p.explanation,
                            practice=({"choice": shown[practice.choice], "correct": practice.correct} if practice else None))
            problems.append(item)
    out = {**contest_out(c, v.phase, now), "problem_list": problems, "answered": len(v.answers),
           "finished": finished, "student_id": v.student_id,
           "ends_clock": datetime.fromtimestamp(c.ends_at).strftime("%H:%M")}         # the school's clock
    if ended:
        out["me"] = standing_out(v.standing) if v.standing else None
        out["standings"] = [standing_out(s) for s in (v.standings or [])]
    return out


# ----------------------------------------------------------------- teachers

@router.get("")
def list_contests(staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    now = s.contests.now()
    return {"contests": [contest_out(c, phase, now) for c, phase in s.contests.list(staff)], "now": now}


@router.post("", status_code=201)
def create_contest(body: ContestIn, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    now = s.contests.now()
    c = s.contests.create(staff, ContestInput(body.title.strip(), body.class_ids, body.question_ids,
                                              starts_at(body, now), body.duration_minutes, body.exam_mode))
    return contest_out(c, c.phase(now), now)


@router.get("/{contest_id}")
def contest_board(contest_id: str, response: Response, staff: Staff = Depends(current_staff),
                  s: SchoolServices = Depends(services)) -> dict:
    response.headers.update(NO_STORE)
    return board_out(s.contests.board(staff, contest_id), s.contests.now())


@router.post("/{contest_id}/end")
def end_contest(contest_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    s.contests.end_now(staff, contest_id)
    return board_out(s.contests.board(staff, contest_id), s.contests.now())


@router.post("/{contest_id}/students/{student_id}/reopen")
def let_student_continue(contest_id: str, student_id: str, staff: Staff = Depends(current_staff),
                         s: SchoolServices = Depends(services)) -> dict:
    s.contests.reopen(staff, contest_id, student_id)
    return board_out(s.contests.board(staff, contest_id), s.contests.now())


@router.delete("/{contest_id}", status_code=204)
def delete_contest(contest_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> None:
    s.contests.delete(staff, contest_id)


# ----------------------------------------------------------------- students

@student_router.get("")
def my_contests(response: Response, learner: Learner | None = Depends(current_learner),
                s: SchoolServices = Depends(services)) -> dict:
    response.headers.update(NO_STORE)
    now = s.contests.now()
    exam = s.contests.exam_for(learner)
    finished = s.contests.finished(learner)
    return {"contests": [{**contest_out(c, phase, now), "finished": c.id in finished} for c, phase in s.contests.for_learner(learner)],
            "exam": exam.id if exam else None, "now": now}


@student_router.get("/{contest_id}")
def contest_page(contest_id: str, response: Response, learner: Learner | None = Depends(current_learner),
                 s: SchoolServices = Depends(services)) -> dict:
    response.headers.update(NO_STORE)
    return student_view_out(s.contests.view(learner, contest_id), s.contests.now())


@student_router.post("/{contest_id}/answers")
def answer(contest_id: str, body: AnswerIn, learner: Learner | None = Depends(current_learner),
           s: SchoolServices = Depends(services)) -> dict:
    sub = s.contests.answer(learner, contest_id, body.problem, body.choice, body.practice)
    if not sub.practice:
        return {"answered": body.choice}          # the verdict waits for the end
    view = s.contests.view(learner, contest_id)
    right = view.options(body.problem).index(view.contest.problems[body.problem].answer_index)
    return {"answered": body.choice, "correct": sub.correct, "right": right,
            "explanation": view.contest.problems[body.problem].explanation}


@student_router.post("/{contest_id}/finish")
def finish(contest_id: str, learner: Learner | None = Depends(current_learner), s: SchoolServices = Depends(services)) -> dict:
    s.contests.finish(learner, contest_id)
    return student_view_out(s.contests.view(learner, contest_id), s.contests.now())
