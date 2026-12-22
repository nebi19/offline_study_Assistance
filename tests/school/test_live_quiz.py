"""Live class quiz: the game rules, the service, and the board and answer screens over HTTP."""

import pytest

from studyassistant.application.school.students import Learner
from studyassistant.domain.errors import AuthenticationFailed, Conflict, NotFound, PermissionDenied, ValidationFailed
from studyassistant.domain.school.live_quiz import LiveGame, LiveQuestion, Phase, Player

from .test_api import admin_token, auth, client  # noqa: F401 (fixtures)
from .test_learning import approve_questions, school, svc  # noqa: F401 (fixtures)

QUESTIONS = [LiveQuestion(f"What is {n} + {n}?", (str(2 * n), "1", "2", "3"), 0) for n in range(3, 6)]


def game(**kw) -> LiveGame:
    return LiveGame("g", "123456", "c", "7A", "u", "Unit 1", "host", QUESTIONS, 20, 1000.0, **kw)


def player(name: str, student_id: str | None = None) -> Player:
    return Player(name, name, f"digest-{name}", student_id)


# ----------------------------------------------------------------- the rules


def test_faster_right_answers_score_more_and_the_last_answer_closes_the_question():
    g = game()
    abebe, sara, kidus = (g.join(player(n)) for n in ("Abebe", "Sara", "Kidus"))
    with pytest.raises(Conflict, match="closed"):
        g.answer(abebe, 0, 0, 1000.0)  # not started
    g.advance(1000.0)
    assert (g.phase, g.index, g.seconds_left()) == (Phase.QUESTION, 0, 20)
    assert g.answer(abebe, 0, 0, 1000.0).points == 1000      # at once: full points
    assert g.answer(sara, 0, 0, 1010.0).points == 750        # half the time gone
    with pytest.raises(Conflict, match="already"):
        g.answer(sara, 0, 1, 1011.0)
    assert g.phase == Phase.QUESTION
    assert g.answer(kidus, 0, 2, 1012.0).points == 0         # wrong; everyone has answered
    assert g.phase == Phase.REVEAL and g.choice_counts() == [2, 0, 1, 0]
    assert [(s.rank, s.player.name) for s in g.standings()] == [(1, "Abebe"), (2, "Sara"), (3, "Kidus")]


def test_time_runs_out_then_the_teacher_moves_on_until_the_end():
    g = game()
    abebe, sara = g.join(player("Abebe")), g.join(player("Sara"))
    g.advance(0.0)
    g.tick(19.5)
    assert g.phase == Phase.QUESTION and g.seconds_left() == 1
    g.tick(20.0)
    assert g.phase == Phase.REVEAL
    with pytest.raises(Conflict, match="Too late"):
        g.answer(abebe, 0, 0, 20.5)
    g.advance(30.0)                       # question 2
    g.advance(31.0)                       # "show the answer now"
    assert (g.phase, g.index) == (Phase.REVEAL, 1)
    g.advance(32.0)
    g.answer(abebe, 2, 0, 32.0)
    g.answer(sara, 2, 0, 32.0)
    assert [s.rank for s in g.standings()] == [1, 1]           # equal scores share first place
    g.advance(40.0)
    assert g.phase == Phase.FINISHED
    with pytest.raises(Conflict, match="finished"):
        g.advance(41.0)
    with pytest.raises(Conflict, match="finished"):
        g.join(player("Late"))


def test_joining_needs_a_free_name_and_a_signed_in_student_keeps_their_place():
    g = game()
    with pytest.raises(ValidationFailed, match="Wait until"):
        g.advance(0.0)                    # nobody to play
    g.join(player("Abebe"))
    with pytest.raises(Conflict, match="already uses"):
        g.join(Player("x", " abebe ", "d"))
    with pytest.raises(ValidationFailed, match="2-20"):
        g.join(Player("y", "A", "d"))
    first = g.join(player("Sara K.", student_id="s1"))
    first.score = 300
    again = g.join(Player("z", "Sara K.", "new-digest", "s1"))
    assert again is first and again.score == 300 and again.token_digest == "new-digest" and len(g.players) == 2


def test_a_game_has_a_sensible_size():
    with pytest.raises(ValidationFailed, match="3-20 questions"):
        LiveGame("g", "1", "c", "7A", "u", "U", "h", QUESTIONS[:2], 20, 0.0)
    with pytest.raises(ValidationFailed, match="seconds"):
        LiveGame("g", "1", "c", "7A", "u", "U", "h", QUESTIONS, 5, 0.0)


# --------------------------------------------------------------- the service


def test_teachers_start_games_for_their_classes_from_approved_questions(svc, school, clock):
    teacher, admin, a, b = school["teacher"], school["admin"], school["7A"], school["7B"]
    with pytest.raises(Conflict, match="3 approved questions"):
        svc.live_quiz.start(teacher, a.id, "g7:u1")
    approve_questions(svc, admin)
    with pytest.raises(PermissionDenied):
        svc.live_quiz.start(teacher, b.id, "g7:u1")          # not their class
    first = svc.live_quiz.start(teacher, a.id, "g7:u1", count=10)
    assert len(first.questions) == 3 and len(first.code) == 6  # all the unit has
    assert svc.live_quiz.for_class(Learner(a.id)) is first and svc.live_quiz.for_class(Learner(b.id)) is None

    second = svc.live_quiz.start(admin, a.id, "g7:u1", count=3, seconds=30)
    assert first.phase == Phase.FINISHED and svc.live_quiz.for_class(Learner(a.id)) is second
    actions = [e.action for e in svc.audit.recent(admin)[:3]]
    assert actions[:3] == ["live_quiz.started", "live_quiz.finished", "live_quiz.started"]


def test_students_join_by_code_answer_and_see_results(svc, school, clock):
    teacher, a, b, sara = school["teacher"], school["7A"], school["7B"], school["sara"]
    approve_questions(svc, school["admin"])
    g = svc.live_quiz.start(teacher, a.id, "g7:u1", count=3)
    with pytest.raises(NotFound, match="code"):
        svc.live_quiz.join("999999", "Abebe", Learner(a.id))
    with pytest.raises(Conflict, match="another class"):
        svc.live_quiz.join(g.code, "Abebe", Learner(b.id))
    guest = svc.live_quiz.join(f" {g.code[:3]} {g.code[3:]} ", "Kidus", None)   # spaces in the code are fine
    signed = svc.live_quiz.join(g.code, "ignored", Learner(a.id, sara.id))
    assert signed.player.name == "Sara" and signed.player.student_id == sara.id

    svc.live_quiz.advance(teacher, g.id)
    right = g.questions[0].answer_index
    game_now, me = svc.live_quiz.answer(g.code, signed.token, 0, right)
    assert me.score == 1000
    svc.live_quiz.answer(g.code, guest.token, 0, (right + 1) % 4)
    assert svc.live_quiz.host(teacher, g.id).phase == Phase.REVEAL
    with pytest.raises(AuthenticationFailed):
        svc.live_quiz.play(g.code, "not-a-token")

    again = svc.live_quiz.join(g.code, "", Learner(a.id, sara.id))            # the page was reloaded
    assert again.player is signed.player and svc.live_quiz.play(g.code, again.token)[1].score == 1000

    svc.live_quiz.end(teacher, g.id)
    assert svc.live_quiz.play(g.code, again.token)[0].phase == Phase.FINISHED   # results stay visible
    with pytest.raises(NotFound):
        svc.live_quiz.join(g.code, "Late", None)


def test_another_teacher_cannot_run_the_board(svc, school):
    approve_questions(svc, school["admin"])
    g = svc.live_quiz.start(school["admin"], school["7B"].id, "g7:u1")
    with pytest.raises(PermissionDenied):
        svc.live_quiz.advance(school["teacher"], g.id)


# ------------------------------------------------------------------ over HTTP


def test_a_whole_game_over_http_never_shows_the_answer_early(client, admin_token):  # noqa: F811
    h = auth(admin_token)
    year = client.post("/api/school/years", headers=h, json={
        "ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30", "make_current": True}).json()
    a = client.post("/api/school/classes", headers=h, json={"academic_year_id": year["id"], "grade": "7", "name": "A"}).json()
    unit = "g7-math:u1"
    for n in range(3):
        q = client.post(f"/api/school/question-bank/units/{unit}/questions", headers=h, json={
            "question": f"What is {n} + {n}?", "options": [str(2 * n + k) for k in range(4)], "answer_index": 0}).json()
        client.post(f"/api/school/question-bank/questions/{q['id']}/review", headers=h, json={"approve": True})

    assert client.post("/api/school/live-quizzes", json={"class_id": a["id"], "unit_id": unit}).status_code == 401
    board = client.post("/api/school/live-quizzes", headers=h, json={"class_id": a["id"], "unit_id": unit, "count": 3})
    assert board.status_code == 201, board.text
    board = board.json()
    assert client.get("/api/live/current", headers={"X-Class-Id": a["id"]}).json()["code"] == board["code"]

    joined = client.post("/api/live/join", headers={"X-Class-Id": a["id"]}, json={"code": board["code"], "name": "Kidus"}).json()
    me = {"X-Player-Token": joined["token"]}
    assert joined["phase"] == "lobby" and joined["name"] == "Kidus"
    assert client.get(f"/api/school/live-quizzes/{board['id']}", headers=h).json()["names"] == ["Kidus"]

    shown = client.post(f"/api/school/live-quizzes/{board['id']}/next", headers=h).json()
    assert shown["phase"] == "question" and "answer_index" not in shown["question"]
    screen = client.get(f"/api/live/{board['code']}", headers=me).json()
    assert screen["question"]["options"] and "answer_index" not in screen["question"]
    assert client.get(f"/api/live/{board['code']}").status_code == 401

    text = screen["question"]["text"]                          # "What is n + n?", options in any order
    right = screen["question"]["options"].index(str(2 * int(text.split()[2])))
    done = client.post(f"/api/live/{board['code']}/answer", headers=me, json={"question": 0, "choice": right}).json()
    assert done["phase"] == "reveal" and done["correct"] and done["rank"] == 1 and done["points"] > 900
    reveal = client.get(f"/api/school/live-quizzes/{board['id']}", headers=h).json()
    assert reveal["question"]["answer_index"] == right and reveal["leaders"][0]["name"] == "Kidus"

    ended = client.post(f"/api/school/live-quizzes/{board['id']}/end", headers=h).json()
    assert ended["phase"] == "finished" and ended["standings"][0]["correct"] == 1
    final = client.get(f"/api/live/{board['code']}", headers=me).json()
    assert final["phase"] == "finished" and final["podium"][0]["name"] == "Kidus"
    assert client.get("/api/live/current", headers={"X-Class-Id": a["id"]}).json()["code"] is None
