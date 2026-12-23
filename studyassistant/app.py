"""HTTP API and the single-page web app, served from one lab PC.

Run with ``scripts/start.sh``
(or ``uvicorn studyassistant.app:create_app --factory --host 0.0.0.0``).
"""

from __future__ import annotations

import json
import os
import shutil
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .api.dependencies import current_learner, learner_outside_exam, legacy_pin_ok
from .api.errors import register_error_handlers
from .api.headers import SecurityHeaders
from .api.routers import auth as auth_routes
from .api.routers import attendance as attendance_routes
from .api.routers import tutoring as tutoring_routes
from .api.pdf_tickets import PdfTickets
from .api.routers import contests as contest_routes
from .api.routers import mastery as mastery_routes
from .api.routers import lesson_plans as lesson_plan_routes
from .api.routers import readiness as readiness_routes
from .api.routers import coverage as coverage_routes
from .api.routers import class_questions as class_questions_routes
from .api.routers import daily_problem as daily_problem_routes
from .api.routers import packs as packs_routes
from .api.routers import my_work as my_work_routes
from .api.routers import answers as answers_routes
from .api.routers import review as review_routes
from .api.routers import my_progress as my_progress_routes
from .api.routers import awards as awards_routes
from .api.routers import highlights as highlights_routes
from .api.routers import gradebook as gradebook_routes
from .api.routers import insights as insights_routes
from .api.routers import learning as learning_routes
from .api.routers import live_quiz as live_quiz_routes
from .api.routers import live_results as live_results_routes
from .api.routers import question_bank as question_bank_routes
from .api.routers import school as school_routes
from .api.routers import students as student_routes
from .api.routers import system as system_routes
from .application.school.students import Learner
from .application.school.system import Probes
from .assistant import GenerationFailed, StudyAssistant, UnitNotFound
from .config import ROOT, Settings, get_settings
from .container import build_school_services
from .curriculum import load_books
from .db import Database
from .domain.errors import AuthenticationFailed, Conflict, PermissionDenied
from .domain.school.entities import Staff
from .domain.school.learning import exercise_key
from .domain.school.roles import Permission
from .index import SearchIndex
from .infrastructure.curriculum_catalog import IndexCatalog
from .infrastructure.jobs import start_daily_work
from .infrastructure.setup_code import SetupCode
from .infrastructure.question_generator import ModelLessonPlanWriter, ModelQuestionGenerator
from .llm import ModelUnavailable, OllamaModel
from .practice import check_answer, save_answer_key
from .translate import Translator

STATIC_DIR = ROOT / "static"


class Turn(BaseModel):
    """An earlier question in the same chat, and the answer the student saw."""

    question: str = Field(max_length=500)
    answer: str = Field(default="", max_length=3000)


class AskRequest(BaseModel):
    unit_id: str
    question: str = Field(min_length=2, max_length=500)
    language: str = "en"
    history: list[Turn] = Field(default_factory=list, max_length=6)


class AnswerKeyRequest(BaseModel):
    """The teacher's answer to one exercise question. No answer at all removes the key."""

    unit_id: str
    question: str = Field(min_length=2, max_length=1200)
    options: list[str] = Field(default_factory=list, max_length=6)
    answer_index: int | None = None
    answer: str = Field(default="", max_length=300)


class QuizRequest(BaseModel):
    unit_id: str
    language: str = "en"


class CheckRequest(BaseModel):
    """A student's answer to one textbook exercise question."""

    unit_id: str
    question: str = Field(min_length=2, max_length=1200)
    answer: str = Field(default="", max_length=300)
    options: list[str] = Field(default_factory=list, max_length=6)
    choice: int | None = None
    context: str = Field(default="", max_length=600)
    section_id: str | None = None  # the lesson the exercise is in
    language: str = "en"
    # How the exercise looks, so a signed-in student can try a wrong answer again later.
    label: str = Field(default="", max_length=20)
    type: Literal["choice", "tf", "open", ""] = ""
    page: int | None = Field(default=None, ge=1, le=2000)


class QuizSubmission(BaseModel):
    answers: list[int | None]
    assignment_id: str | None = None  # when the quiz was set as class work


class VisibilityRequest(BaseModel):
    unit_id: str
    hidden: bool


class QuietTime:
    """How long nobody has used the app, so slow work waits until students are away."""

    def __init__(self) -> None:
        self._last = time.monotonic()

    def reset(self) -> None:
        self._last = time.monotonic()

    def seconds(self) -> float:
        return time.monotonic() - self._last


class RequestWatcher:
    """ASGI middleware: any request except a health check means somebody is here."""

    def __init__(self, app, quiet: QuietTime) -> None:
        self.app, self.quiet = app, quiet

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] == "http" and scope["path"] != "/api/health":
            self.quiet.reset()
        await self.app(scope, receive, send)


def load_assistant(settings: Settings) -> StudyAssistant:
    """The assistant with the real local model, index and database."""
    if not SearchIndex.exists(settings.index_dir):
        raise SystemExit("No search index yet. Run: scripts/setup.sh (or python -m studyassistant.build)")
    return StudyAssistant(
        SearchIndex.load(settings.index_dir),
        OllamaModel(settings.ollama_url, settings.chat_model, settings.embed_model, num_gpu=settings.num_gpu),
        Database(settings.db_path),
        cache_dir=settings.data_dir / "summaries",
        top_k=settings.top_k,
        min_score=settings.min_score,
        translator=Translator(settings.translation_model_dir),
        translate_quizzes=settings.translate_quizzes,
        context_chars=settings.context_chars,
    )


def create_app(assistant: StudyAssistant | None = None, status=None) -> FastAPI:
    """Build the app. Tests pass a ready ``assistant`` with a fake model."""
    # The API description is for developers (API_DOCS=1); a school's server does not publish it.
    docs = os.getenv("API_DOCS") == "1"
    app = FastAPI(title="Offline AI Study Assistant", docs_url="/api/docs" if docs else None, redoc_url=None,
                  openapi_url="/api/openapi.json" if docs else None)
    settings = get_settings()
    teacher_pin = os.getenv("TEACHER_PIN", "")

    real = assistant is None  # not a test
    if assistant is None:
        assistant = load_assistant(settings)
        model = assistant.model
        status = status or model.status
        threading.Thread(target=model.warm_up, daemon=True).start()
    app.state.assistant = assistant
    # The school module shares the assistant's database (one SQLite file per school).
    app.state.school = build_school_services(
        assistant.db.engine,
        catalog=IndexCatalog(lambda: app.state.assistant.index.units),
        generator=ModelQuestionGenerator(lambda unit_id, count: app.state.assistant.generate_questions(unit_id, count)),
        lesson_writer=ModelLessonPlanWriter(lambda section_id, minutes: app.state.assistant.write_lesson_plan(section_id, minutes)),
    )
    # The first admin can only be made with a one-time code that the server prints (setup_code.py).
    db_path = assistant.db.engine.path
    app.state.setup_code = SetupCode(None if db_path == ":memory:" else Path(db_path).parent / "setup-code.txt")
    if not app.state.school.setup.is_configured():
        app.state.setup_code.issue()
    register_error_handlers(app)
    app.include_router(auth_routes.router)
    app.include_router(school_routes.router)
    app.include_router(student_routes.staff_router)
    app.include_router(student_routes.student_router)
    app.include_router(learning_routes.staff_router)
    app.include_router(learning_routes.student_router)
    app.include_router(question_bank_routes.router)
    app.include_router(live_quiz_routes.staff_router)
    app.include_router(live_quiz_routes.student_router)
    app.include_router(live_results_routes.router)
    app.include_router(live_results_routes.student_router)
    app.include_router(insights_routes.router)
    app.include_router(awards_routes.staff_router)
    app.include_router(awards_routes.student_router)
    app.include_router(highlights_routes.router)
    app.include_router(attendance_routes.router)
    app.include_router(tutoring_routes.router)
    app.include_router(tutoring_routes.student_router)
    app.include_router(contest_routes.router)
    app.include_router(contest_routes.student_router)
    app.include_router(mastery_routes.router)
    app.include_router(mastery_routes.student_router)
    app.include_router(lesson_plan_routes.router)
    app.include_router(readiness_routes.router)
    app.include_router(readiness_routes.student_router)
    app.include_router(coverage_routes.router)
    app.include_router(class_questions_routes.router)
    app.include_router(class_questions_routes.student_router)
    app.include_router(daily_problem_routes.router)
    app.include_router(daily_problem_routes.student_router)
    app.include_router(packs_routes.router)
    app.include_router(my_work_routes.student_router)
    app.include_router(answers_routes.router)
    app.include_router(answers_routes.student_router)
    app.include_router(review_routes.student_router)
    app.include_router(my_progress_routes.student_router)
    app.include_router(gradebook_routes.router)
    app.include_router(system_routes.router)
    app.include_router(system_routes.data_router)
    app.state.probes = Probes(
        free_disk=lambda: shutil.disk_usage(settings.data_dir if settings.data_dir.exists() else ROOT).free,
        model=lambda: status() if status else None,
        units=lambda: len(app.state.assistant.index.units),
    )
    quiet = QuietTime()
    app.add_middleware(RequestWatcher, quiet=quiet)
    app.add_middleware(SecurityHeaders)
    if real:
        start_daily_work(app.state.school.system.daily)
        start_daily_work(lambda: app.state.school.question_bank.write_ahead(quiet.seconds()), every=10 * 60)

    def get_assistant() -> StudyAssistant:
        return app.state.assistant

    # Textbook PDFs that are present on this PC, so students can open the real pages.
    textbooks_dir = settings.textbooks_dir.resolve()
    pdfs: dict[str, tuple[Path, int]] = {}
    if settings.books_file.exists():
        for book in load_books(settings.books_file):
            path = (textbooks_dir / book.get("file", "")).resolve()
            if path.is_file() and path.parent == textbooks_dir:
                pdfs[book["id"]] = (path, int(book.get("page_offset", 0)))

    pdf_tickets = PdfTickets()

    def pdf_info(book_id: str, ticket: str) -> dict | None:
        if book_id not in pdfs:
            return None
        query = f"?ticket={ticket}" if ticket else ""
        return {"url": f"/api/books/{book_id}/pdf{query}", "page_offset": pdfs[book_id][1]}

    def check_teacher(permission: Permission, authorization: str, pin: str) -> Staff | None:
        """A signed-in staff member with ``permission``. Only before the school is set
        up, when there are no staff accounts yet, does the shared TEACHER_PIN count."""
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() == "bearer" and token.strip():
            staff = app.state.school.auth.authenticate(token.strip())
            if not staff.can(permission):
                raise PermissionDenied("You do not have permission to do this", permission=str(permission))
            return staff
        if app.state.school.setup.is_configured():
            raise AuthenticationFailed("Staff sign-in required")
        if not legacy_pin_ok(pin):
            raise AuthenticationFailed("Teacher PIN required")
        return None

    def require_teacher(permission: Permission):
        def guard(x_teacher_pin: str = Header(default=""), authorization: str = Header(default="")) -> Staff | None:
            return check_teacher(permission, authorization, x_teacher_pin)

        return guard

    def class_opens(learner: Learner | None, unit_id: str) -> bool:
        """With a class chosen, the class's own unit choices decide (True: the class may
        open it even if hidden school-wide). Without one, the school-wide setting applies."""
        if learner is None:
            return False
        if unit_id not in app.state.school.learning.visible_unit_ids(learner.class_section_id):
            raise HTTPException(404, "Unit not found")
        return True

    def who(learner: Learner | None) -> dict:
        if learner is None:
            return {}
        return {"class_section_id": learner.class_section_id, "student_id": learner.student_id}

    # -------------------------------------------------------------- library

    @app.get("/api/health")
    def health(a: StudyAssistant = Depends(get_assistant)) -> dict:
        return {
            "units": len(a.index.units),
            "passages": len(a.index.chunks),
            "model": status() if status else None,
            "teacher_pin": bool(teacher_pin),
            "school_configured": app.state.school.setup.is_configured(),
            "amharic_translation": a.translator is not None,
        }

    @app.get("/api/library")
    def library(
        include_hidden: bool = False,
        x_student_token: str = Header(default=""),
        x_class_id: str = Header(default=""),
        learner: Learner | None = Depends(current_learner),
        a: StudyAssistant = Depends(get_assistant),
    ) -> dict:
        hidden = a.db.hidden_units()
        if learner is not None:
            # What this class sees: its own choices for its grade, the school's for other grades.
            visible = app.state.school.learning.visible_unit_ids(learner.class_section_id)
            hidden = set(a.index.units) - visible
        ticket = pdf_tickets.issue(x_student_token.strip(), x_class_id.strip()) if learner is not None else ""
        grades: dict[int, list[dict]] = {}
        for unit in sorted(a.index.units.values(), key=lambda u: (u.grade, u.book_id, u.number)):
            if unit.id in hidden and not include_hidden:
                continue
            grades.setdefault(unit.grade, []).append(
                {
                    "id": unit.id,
                    "number": unit.number,
                    "title": unit.title,
                    "book": unit.book_title,
                    "hidden": unit.id in hidden,
                    "pdf": pdf_info(unit.book_id, ticket),
                    "sections": [
                        {"id": s.id, "number": s.number, "title": s.title, "pages": s.pages_label, "first_page": s.first_page}
                        for s in unit.sections
                    ],
                }
            )
        return {"grades": [{"grade": g, "units": units} for g, units in sorted(grades.items())]}

    @app.get("/api/sections/{section_id}")
    def section(
        section_id: str,
        authorization: str = Header(default=""),
        learner: Learner | None = Depends(learner_outside_exam),
        a: StudyAssistant = Depends(get_assistant),
    ) -> dict:
        unit_id = section_id.rsplit(":s", 1)[0]
        # Staff also read hidden units, to choose exercises from them.
        staff = check_teacher(Permission.UNITS_MANAGE, authorization, "") if authorization else None
        try:
            unit = a.unit(unit_id, staff is not None or class_opens(learner, unit_id))
        except UnitNotFound:
            raise HTTPException(404, "Unit not found") from None
        sec = next((s for s in unit.sections if s.id == section_id), None)
        if sec is None:
            raise HTTPException(404, "Section not found")
        return {
            "id": sec.id,
            "unit": f"Unit {unit.number}: {unit.title}",
            "number": sec.number,
            "title": sec.title,
            "pages": [{"page": p, "text": t} for p, t in sec.text_by_page],
        }

    @app.get("/api/books/{book_id}/pdf")
    def book_pdf(book_id: str, ticket: str = "") -> FileResponse:
        """The textbook itself, shown in the browser's own PDF viewer. Closed during an exam, like the rest."""
        if book_id not in pdfs:
            raise HTTPException(404, "This textbook is not on this computer")
        school = app.state.school
        exam = school.contests.exam_for(pdf_tickets.learner(ticket, school.student_auth))
        if exam is not None:
            raise Conflict("An exam is running. The textbook opens again when it ends.", exam=exam.id, ends_at=exam.ends_at)
        # no-cache: the browser asks again each time, so a copy from before the exam is not shown during it.
        return FileResponse(pdfs[book_id][0], media_type="application/pdf", headers={"Cache-Control": "no-cache"})

    # ------------------------------------------------------------ AI features

    @app.post("/api/ask")
    def ask(
        req: AskRequest, learner: Learner | None = Depends(learner_outside_exam), a: StudyAssistant = Depends(get_assistant)
    ) -> StreamingResponse:
        opens = class_opens(learner, req.unit_id)
        try:
            a.unit(req.unit_id, opens)
        except UnitNotFound:
            raise HTTPException(404, "Unit not found") from None

        def events() -> Iterator[bytes]:
            try:
                history = [turn.model_dump() for turn in req.history]
                for event in a.ask(req.unit_id, req.question, req.language, history, who=who(learner), include_hidden=opens):
                    yield (json.dumps(event, ensure_ascii=False) + "\n").encode()
            except ModelUnavailable as exc:
                yield (json.dumps({"type": "error", "message": str(exc)}) + "\n").encode()

        return StreamingResponse(events(), media_type="application/x-ndjson")

    @app.post("/api/check")
    def check(
        req: CheckRequest, learner: Learner | None = Depends(learner_outside_exam), a: StudyAssistant = Depends(get_assistant)
    ) -> dict:
        opens = class_opens(learner, req.unit_id)
        try:
            result = _call(
                lambda: check_answer(
                    a, req.unit_id, req.question, req.answer, req.options, req.choice, req.context, req.language,
                    include_hidden=opens,
                )
            )
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        in_unit = any(s.id == req.section_id for s in a.index.units[req.unit_id].sections)
        surely_wrong = result.get("correct") is False and result.get("checked_by") in ("calculator", "teacher")
        signed_in = learner is not None and learner.student_id is not None
        exercise = {"question": req.question, "label": req.label, "context": req.context, "type": req.type,
                    "options": req.options if req.type != "open" else [], "page": req.page}
        # What they answered and what the check said, to look back at in "My work".
        given = {**exercise, "type": req.type or ("choice" if req.options else "open"), "answer": req.answer, "choice": req.choice,
                 "right_text": result.get("expected"), "right_choice": result.get("answer_index"),
                 "explanation": result.get("explanation"), "checked_by": result.get("checked_by")}
        a.db.log_exercise(
            req.unit_id, result.get("correct"), section_id=req.section_id if in_unit else None,
            exercise_key=exercise_key(req.section_id, req.question, req.options, req.context) if in_unit else None,
            exercise_json=json.dumps(exercise, ensure_ascii=False) if in_unit and surely_wrong and signed_in and req.type else None,
            given_json=json.dumps(given, ensure_ascii=False) if signed_in else None,
            checked_by=result.get("checked_by"),
            **who(learner))
        return result

    @app.get("/api/units/{unit_id}/summary")
    def summary(
        unit_id: str,
        language: str = "en",
        refresh: bool = False,
        x_teacher_pin: str = Header(default=""),
        authorization: str = Header(default=""),
        learner: Learner | None = Depends(learner_outside_exam),
        a: StudyAssistant = Depends(get_assistant),
    ) -> dict:
        opens = class_opens(learner, unit_id)
        if refresh:
            # Writing a new summary keeps the model busy for minutes and replaces
            # the saved one for everybody: a teacher's decision, not a student's.
            check_teacher(Permission.UNITS_MANAGE, authorization, x_teacher_pin)
        return _call(lambda: a.summary(unit_id, language, refresh=refresh, include_hidden=opens))

    @app.post("/api/quizzes")
    def new_quiz(
        req: QuizRequest, learner: Learner | None = Depends(learner_outside_exam), a: StudyAssistant = Depends(get_assistant)
    ) -> dict:
        opens = class_opens(learner, req.unit_id)
        _call(lambda: a.unit(req.unit_id, include_hidden=opens))  # 404 for a unit this class cannot open
        # Approved questions from the school's bank make a quiz at once; otherwise the model writes one.
        ready = app.state.school.question_bank.quiz_questions(req.unit_id)
        if ready is not None:
            return _call(lambda: {**a.quiz_from_questions(req.unit_id, ready, req.language), "from_bank": True})
        if learner is not None and app.state.school.learning.quiz_waits_for_teacher(learner, req.unit_id):
            raise Conflict("Your teacher is still checking the questions for this quiz. Try again later.")
        return _call(lambda: a.create_quiz(req.unit_id, req.language, include_hidden=opens))

    @app.post("/api/quizzes/{quiz_id}/submit")
    def submit_quiz(
        quiz_id: str,
        req: QuizSubmission,
        learner: Learner | None = Depends(learner_outside_exam),
        a: StudyAssistant = Depends(get_assistant),
    ) -> dict:
        record = who(learner)
        if req.assignment_id and learner is not None:
            assignment = app.state.school.learning.assignment_for(learner, req.assignment_id)
            quiz = a.db.get_quiz(quiz_id)
            if quiz is None or str(assignment.kind) != "quiz" or quiz["unit_id"] != assignment.unit_id:
                raise HTTPException(422, "This quiz does not belong to that assignment")
            record["assignment_id"] = assignment.id
        return _call(lambda: a.submit_quiz(quiz_id, req.answers, who=record))

    # ---------------------------------------------------------------- teacher

    @app.get("/api/teacher/overview", dependencies=[Depends(require_teacher(Permission.INSIGHTS_VIEW))])
    def teacher_overview(a: StudyAssistant = Depends(get_assistant)) -> dict:
        stats = a.db.unit_stats()
        hidden = a.db.hidden_units()
        units = []
        for unit in sorted(a.index.units.values(), key=lambda u: (u.grade, u.book_id, u.number)):
            s = stats.get(unit.id, {})
            units.append(
                {
                    "id": unit.id,
                    "grade": unit.grade,
                    "title": f"Unit {unit.number}: {unit.title}",
                    "hidden": unit.id in hidden,
                    "questions": s.get("questions", 0),
                    "unanswered": s.get("unanswered", 0),
                    "quiz_attempts": s.get("quiz_attempts", 0),
                    "quiz_average": s.get("quiz_average"),
                    "top_questions": a.db.top_questions(unit.id),
                }
            )
        return {"units": units}

    @app.get("/api/teacher/answer-keys/{unit_id}", dependencies=[Depends(require_teacher(Permission.ANSWER_KEYS_MANAGE))])
    def answer_keys(unit_id: str, a: StudyAssistant = Depends(get_assistant)) -> dict:
        names = {s.id: s.full_name for s in app.state.school.staff.names()}
        return {"keys": [{**k, "set_by": names.get(k["set_by"])} for k in a.db.answer_keys(unit_id)]}

    @app.put("/api/teacher/answer-keys")
    def put_answer_key(
        req: AnswerKeyRequest,
        staff: Staff | None = Depends(require_teacher(Permission.ANSWER_KEYS_MANAGE)),
        a: StudyAssistant = Depends(get_assistant),
    ) -> dict:
        try:
            saved = _call(
                lambda: save_answer_key(a, req.unit_id, req.question, req.options, req.answer_index, req.answer,
                                        staff.id if staff else None)
            )
            if staff:
                app.state.school.audit.record(staff, "answer_key.set" if saved["saved"] else "answer_key.removed",
                                              "unit", req.unit_id, question=req.question[:120])
            return saved
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None

    @app.post("/api/teacher/visibility", dependencies=[Depends(require_teacher(Permission.UNITS_MANAGE))])
    def set_visibility(req: VisibilityRequest, a: StudyAssistant = Depends(get_assistant)) -> dict:
        if req.unit_id not in a.index.units:
            raise HTTPException(404, "Unit not found")
        a.db.set_unit_hidden(req.unit_id, req.hidden)
        return {"unit_id": req.unit_id, "hidden": req.hidden}

    # ----------------------------------------------------------------- static

    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

        @app.get("/", include_in_schema=False)
        def index() -> FileResponse:
            # Always revalidate the page so browsers pick up new ?v= stylesheet/script links.
            return FileResponse(STATIC_DIR / "index.html", headers={"Cache-Control": "no-cache"})

        @app.get("/favicon.ico", include_in_schema=False)
        def favicon() -> FileResponse:
            return FileResponse(STATIC_DIR / "icon.svg", media_type="image/svg+xml")

        @app.get("/admin", include_in_schema=False)
        def admin() -> FileResponse:
            # School administration (staff sign in there).
            return FileResponse(STATIC_DIR / "admin" / "index.html", headers={"Cache-Control": "no-cache"})

    return app


def _call(fn):
    try:
        return fn()
    except UnitNotFound:
        raise HTTPException(404, "Not found") from None
    except ModelUnavailable as exc:
        raise HTTPException(503, str(exc)) from None
    except GenerationFailed as exc:
        raise HTTPException(502, str(exc)) from None
