"""Finished live quizzes are kept: students look back at their own answers, teachers see hard questions."""

import pytest

from studyassistant.application.school.students import Learner
from studyassistant.domain.errors import NotFound, PermissionDenied
from studyassistant.domain.school.live_quiz import LiveGame, LiveQuestion, Player

from .test_api import admin_token, auth, client, student_session  # noqa: F401 (fixtures)
from .test_learning import approve_questions, school, svc  # noqa: F401 (fixtures)


def play(svc, school, clock, *, finish: str = "advance"):
    """7A plays: Sara (signed in) answers everything right, Kidus (guest) gets the first wrong."""
    teacher, a, sara = school["teacher"], school["7A"], school["sara"]
    approve_questions(svc, school["admin"])
    g = svc.live_quiz.start(teacher, a.id, "g7:u1", count=3)
    signed = svc.live_quiz.join(g.code, "", Learner(a.id, sara.id))
    guest = svc.live_quiz.join(g.code, "Kidus", Learner(a.id))
    svc.live_quiz.advance(teacher, g.id)
    for no in range(3):
        right = g.questions[no].answer_index
        clock.t += 4
        svc.live_quiz.answer(g.code, signed.token, no, right)
        svc.live_quiz.answer(g.code, guest.token, no, right if no else (right + 1) % 4)
        if finish == "end" and no == 1:
            svc.live_quiz.end(teacher, g.id)
            return g
        svc.live_quiz.advance(teacher, g.id)     # reveal → next question (or the end after the last)
    assert g.phase == "finished"
    return g


def test_a_finished_game_is_kept_once_with_every_answer(svc, school, clock):
    g = play(svc, school, clock)
    kept = svc.live_results.report(school["teacher"], g.id).game
    assert (kept.asked, kept.ended_early, [p.name for p in kept.players]) == (3, False, ["Sara", "Kidus"])
    sara, kidus = kept.players
    assert sara.student_id == school["sara"].id and kidus.student_id is None       # guests are not linked
    assert [a.correct for _, a in kidus.answers] == [False, True, True] and sara.answer(0).seconds == 4.0
    assert kept.questions[0].question == g.questions[0].question

    # Saving again (the teacher presses End after the game finished, a second start ...) changes nothing.
    assert svc.live_results.ctx.live_results.save(g.result(clock.now() + 99)) is False
    svc.live_quiz.end(school["teacher"], g.id)
    assert len(svc.live_results.for_class(school["teacher"], school["7A"].id)) == 1


def test_ending_early_keeps_the_questions_asked_so_far(svc, school, clock):
    g = play(svc, school, clock, finish="end")
    kept = svc.live_results.report(school["teacher"], g.id).game
    assert kept.ended_early and kept.asked == 2 and len(kept.questions) == 2


def test_a_game_ended_in_the_lobby_or_replaced_unplayed_is_not_kept(svc, school):
    approve_questions(svc, school["admin"])
    g = svc.live_quiz.start(school["teacher"], school["7A"].id, "g7:u1", count=3)
    svc.live_quiz.join(g.code, "Kidus", None)
    svc.live_quiz.start(school["teacher"], school["7A"].id, "g7:u1", count=3)   # replaces the first
    assert svc.live_results.for_class(school["teacher"], school["7A"].id) == []


def test_students_see_only_their_own_games_and_answers(svc, school, clock):
    g = play(svc, school, clock)
    a, sara, abebe = school["7A"], school["sara"], school["abebe"]
    [item] = svc.my_work.history(Learner(a.id, sara.id), "live").items
    assert (str(item.kind), item.id, item.title, item.score.right, item.score.total) == ("live", g.id, g.unit_label, 3, 3)
    assert svc.my_work.history(Learner(a.id, abebe.id)).items == []               # did not play
    review = svc.live_results.review(Learner(a.id, sara.id), g.id)
    assert review.me.name == "Sara" and review.me.correct == 3
    with pytest.raises(NotFound):
        svc.live_results.review(Learner(a.id, abebe.id), g.id)
    with pytest.raises(PermissionDenied):
        svc.live_results.review(Learner(a.id), g.id)


def test_teachers_see_hard_questions_for_their_classes_only(svc, school, clock):
    g = play(svc, school, clock)
    report = svc.live_results.report(school["teacher"], g.id)
    assert [(q.percent_correct, q.hard, q.answered) for q in report.questions] == \
        [(50, False, 2), (100, False, 2), (100, False, 2)]
    assert report.game.average_percent() == 83
    other = svc.staff.create(school["admin"], "Hana Girma", "hana", "temporary1", ["teacher"])
    with pytest.raises(PermissionDenied):
        svc.live_results.report(other, g.id)
    with pytest.raises(PermissionDenied):
        svc.live_results.for_class(other, school["7A"].id)


def test_hard_questions_are_those_fewer_than_35_percent_got_right():
    qs = [LiveQuestion(f"Q{n}", ("a", "b", "c", "d"), 0) for n in range(3)]
    g = LiveGame("g", "123456", "c", "7A", "u", "Unit 1", "host", qs, 20, 0.0)
    players = [g.join(Player(n, n, n)) for n in ("Abebe", "Sara", "Kidus")]
    g.advance(0.0)
    g.answer(players[0], 0, 0, 1.0)
    g.answer(players[1], 0, 1, 1.0)                # Kidus does not answer: counts as not right
    result = g.result(30.0)
    assert result.percent_correct(0) == 33 and result.hard(0)
    assert g.asked == 1 and len(result.questions) == 1


def test_retention_takes_the_names_off_old_live_results(svc, school, clock, engine):
    g = play(svc, school, clock)
    from studyassistant.infrastructure.school.system import SqlPrivacyRepository
    assert SqlPrivacyRepository(engine).forget_activity_before(clock.now() + 1) >= 2
    kept = svc.live_results.report(school["teacher"], g.id).game
    assert [(p.student_id, p.name) for p in kept.players] == [(None, "Player 1"), (None, "Player 2")]
    assert svc.live_results.ctx.live_results.played_by(school["sara"].id) == []


# ------------------------------------------------------------------ over HTTP


def test_a_signed_in_student_reviews_a_live_quiz_over_http(client, admin_token):  # noqa: F811
    h = auth(admin_token)
    year = client.post("/api/school/years", headers=h, json={
        "ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30", "make_current": True}).json()
    a = client.post("/api/school/classes", headers=h, json={"academic_year_id": year["id"], "grade": "7", "name": "A"}).json()["id"]
    client.post("/api/school/students/import?commit=true", headers=h, content="roster_no,full_name,class\n1,Abebe Kebede,7A\n".encode())
    [card] = client.post(f"/api/school/classes/{a}/cards", headers=h).json()["cards"]
    me = {"X-Student-Token": student_session(client, card)}
    unit = "g7-math:u1"
    for n in range(3):
        q = client.post(f"/api/school/question-bank/units/{unit}/questions", headers=h, json={
            "question": f"What is {n} + {n}?", "options": [str(2 * n + k) for k in range(4)], "answer_index": 0}).json()
        client.post(f"/api/school/question-bank/questions/{q['id']}/review", headers=h, json={"approve": True})

    board = client.post("/api/school/live-quizzes", headers=h, json={"class_id": a, "unit_id": unit, "count": 3}).json()
    joined = client.post("/api/live/join", headers=me, json={"code": board["code"], "name": ""}).json()
    guest = client.post("/api/live/join", headers={"X-Class-Id": a}, json={"code": board["code"], "name": "Kidus"}).json()
    player = {"X-Player-Token": joined["token"]}
    assert joined["name"] == "Abebe K."
    client.post(f"/api/school/live-quizzes/{board['id']}/next", headers=h)
    screen = client.get(f"/api/live/{board['code']}", headers=player).json()
    right = screen["question"]["options"].index(str(2 * int(screen["question"]["text"].split()[2])))
    client.post(f"/api/live/{board['code']}/answer", headers=player, json={"question": 0, "choice": right})
    client.post(f"/api/school/live-quizzes/{board['id']}/end", headers=h)

    final = client.get(f"/api/live/{board['code']}", headers=player).json()
    assert final["phase"] == "finished" and final["game_id"] == board["id"]
    guest_final = client.get(f"/api/live/{board['code']}", headers={"X-Player-Token": guest["token"]}).json()
    assert guest_final["game_id"] is None                       # nothing to look back at without signing in

    [mine] = client.get("/api/student/my-work/done?only=live", headers=me).json()["done"]
    assert (mine["kind"], mine["link"], mine["score"]) == ("live", f"#review/live/{board['id']}", {"right": 1, "total": 1})
    review = client.get(f"/api/student/live-results/{board['id']}", headers=me).json()
    [q] = review["questions"]
    assert (q["my_choice"], q["answer_index"], q["correct"]) == (right, right, True)
    assert [p["name"] for p in review["podium"]] == ["Abebe K.", "Kidus"]
    assert "standings" not in review and "Kidus" not in str(review["questions"])
    assert client.get(f"/api/student/live-results/{board['id']}", headers={"X-Class-Id": a}).status_code == 403

    games = client.get(f"/api/school/live-results?class_id={a}", headers=h).json()["games"]
    assert [(g["id"], g["players"], g["asked"], g["ended_early"]) for g in games] == [(board["id"], 2, 1, True)]
    report = client.get(f"/api/school/live-results/{board['id']}", headers=h).json()
    assert [(x["percent_correct"], x["hard"]) for x in report["questions"]] == [(50, False)]
    assert [(p["name"], p["signed_in"]) for p in report["standings"]] == [("Abebe K.", True), ("Kidus", False)]
    assert client.get(f"/api/school/live-results?class_id={a}").status_code == 401
