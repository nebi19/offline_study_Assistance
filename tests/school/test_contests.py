"""Class contests and exam mode: the rules (standings, penalties, option order) and who may do what."""

import pytest

from studyassistant.application.school.contests import ContestInput
from studyassistant.application.school.question_bank import QuestionInput
from studyassistant.application.school.students import Learner, RosterRow
from studyassistant.domain.errors import Conflict, NotFound, PermissionDenied, ValidationFailed
from studyassistant.domain.school.contests import (
    Contest,
    Entrant,
    Phase,
    Problem,
    Submission,
    letter,
    option_order,
    problem_stats,
    standings,
)

from .test_api import admin_token, auth, client, student_session  # noqa: F401 (fixtures)
from .test_learning import school, svc  # noqa: F401 (fixtures)
from .test_tutoring import signed_in

START = 1_800_000_000.0


def contest(problems=3, **kw) -> Contest:
    ps = tuple(Problem(f"q{n}", "g7:u1", f"{n} + {n}?", ("0", "1", "2", "3"), 1, "") for n in range(problems))
    return Contest(**{"id": "c1", "title": "Friday contest", "created_by": "t", "starts_at": START,
                      "duration_minutes": 30, "exam_mode": False, "problems": ps, "class_ids": ("a",), **kw})


def sub(student, no, correct, minutes, practice=False):
    return Submission(student, no, 1 if correct else 0, correct, START + minutes * 60, practice)


# ------------------------------------------------------------------ rules

def test_a_contest_must_be_well_formed():
    with pytest.raises(ValidationFailed):
        contest(problems=2)
    with pytest.raises(ValidationFailed):
        contest(duration_minutes=2)
    with pytest.raises(ValidationFailed):
        contest(title="x")
    with pytest.raises(ValidationFailed):
        contest(class_ids=())
    c = contest()
    assert c.ends_at == START + 30 * 60
    assert [c.phase(START - 1), c.phase(START), c.phase(c.ends_at)] == [Phase.UPCOMING, Phase.RUNNING, Phase.ENDED]
    assert contest(ended_early_at=START + 60).phase(START + 120) == Phase.ENDED
    assert [letter(n) for n in range(3)] == ["A", "B", "C"]


def test_options_are_shuffled_the_same_way_every_time_but_differently_per_student():
    first = option_order("c1", "s1", 0)
    assert sorted(first) == [0, 1, 2, 3] and first == option_order("c1", "s1", 0)
    orders = {tuple(option_order("c1", f"s{n}", 0)) for n in range(20)}
    assert len(orders) > 3


def test_more_solved_wins_then_less_time_and_ties_share_a_rank():
    c = contest()
    people = [Entrant("s1", "Abebe", "7A"), Entrant("s2", "Sara", "7A"), Entrant("s3", "Kebede", "7B"), Entrant("s4", "Liya", "7B")]
    subs = [
        sub("s1", 0, True, 3), sub("s1", 1, True, 10), sub("s1", 2, False, 12),   # 2 solved, 13 minutes
        sub("s2", 0, True, 2), sub("s2", 1, True, 4),                              # 2 solved, 6 minutes
        sub("s3", 0, True, 2), sub("s3", 1, True, 4),                              # tied with Sara
        sub("s4", 0, True, 1, practice=True),                                      # practice does not count
    ]
    table = standings(c, people, subs)
    assert [(s.rank, s.entrant.name, s.solved, s.penalty_minutes) for s in table] == [
        (1, "Kebede", 2, 6), (1, "Sara", 2, 6), (3, "Abebe", 2, 13), (4, "Liya", 0, 0)]
    assert table[2].wrong_problems == {2} and table[2].answered == 3

    stats = problem_stats(c, subs)
    assert [(p.answered, p.correct) for p in stats] == [(3, 3), (3, 3), (1, 0)]
    assert stats[2].common_wrong == 0 and stats[2].percent == 0


# ------------------------------------------------------------------ service

@pytest.fixture
def arena(svc, school):  # noqa: F811
    admin, teacher, a, b = school["admin"], school["teacher"], school["7A"], school["7B"]
    ids = []
    for n in range(4):
        q = svc.question_bank.add(admin, "g7:u1", QuestionInput(f"What is {n} + {n}?", [str(2 * n + k) for k in range(4)], 0))
        svc.question_bank.review(admin, q.id, True)
        ids.append(q.id)
    draft = svc.question_bank.add(admin, "g7:u1", QuestionInput("Not checked yet?", ["1", "2", "3", "4"], 0))
    svc.students.import_roster(admin, [RosterRow(2, "1", "Kebede", "M")], class_id=b.id, commit=True)
    cards = {c.student.full_name: c for k in (a, b) for c in svc.students.issue_cards(admin, k.id)}
    tokens = {name: signed_in(svc, card) for name, card in cards.items()}
    learners = {name: svc.student_auth.learner(token) for name, token in tokens.items()}
    return {**school, "questions": ids, "draft": draft.id, "learners": learners}


def setting(arena, clock, **kw):
    data = {"title": "Friday contest", "class_ids": [arena["7A"].id], "question_ids": arena["questions"][:3],
            "starts_at": clock.now() + 600, "duration_minutes": 20, "exam_mode": True, **kw}
    return ContestInput(**data)


def test_teachers_set_contests_for_their_own_classes_from_approved_questions(svc, arena, clock):
    teacher = arena["teacher"]
    with pytest.raises(PermissionDenied):                                  # 7B is not theirs
        svc.contests.create(teacher, setting(arena, clock, class_ids=[arena["7B"].id]))
    with pytest.raises(ValidationFailed, match="approved"):
        svc.contests.create(teacher, setting(arena, clock, question_ids=[*arena["questions"][:2], arena["draft"]]))
    with pytest.raises(ValidationFailed, match="past"):
        svc.contests.create(teacher, setting(arena, clock, starts_at=clock.now() - 3600))

    c = svc.contests.create(teacher, setting(arena, clock))
    assert [x.id for x, phase in svc.contests.list(teacher)] == [c.id]
    assert [x.id for x, _ in svc.contests.list(arena["admin"])] == [c.id]
    assert svc.contests.board(teacher, c.id).students == 2

    svc.contests.delete(teacher, c.id)                                    # not started: may be taken back
    assert svc.contests.list(teacher) == []

    c = svc.contests.create(teacher, setting(arena, clock))
    clock.t += 601
    with pytest.raises(Conflict):
        svc.contests.delete(teacher, c.id)
    svc.contests.end_now(arena["admin"], c.id)
    assert svc.contests.board(teacher, c.id).phase == Phase.ENDED


def test_students_answer_once_see_verdicts_after_the_end_and_may_practise(svc, arena, clock):
    c = svc.contests.create(arena["teacher"], setting(arena, clock))
    abebe, sara, kebede = (arena["learners"][n] for n in ("Abebe", "Sara", "Kebede"))

    assert [x.id for x, phase in svc.contests.for_learner(abebe)] == [c.id]
    assert svc.contests.for_learner(kebede) == []                         # 7B is not in it
    with pytest.raises(NotFound):
        svc.contests.view(kebede, c.id)
    with pytest.raises(PermissionDenied):
        svc.contests.view(Learner(arena["7A"].id), c.id)                  # must sign in
    with pytest.raises(Conflict, match="not started"):
        svc.contests.answer(abebe, c.id, 0, 0)

    clock.t += 600
    view = svc.contests.view(abebe, c.id)
    right = view.options(0).index(c.problems[0].answer_index)            # where the right answer is shown to Abebe
    svc.contests.answer(abebe, c.id, 0, right)
    with pytest.raises(Conflict, match="already"):
        svc.contests.answer(abebe, c.id, 0, (right + 1) % 4)
    clock.t += 60
    svc.contests.answer(sara, c.id, 0, (svc.contests.view(sara, c.id).options(0).index(0) + 1) % 4)

    running = svc.contests.view(abebe, c.id)
    assert running.phase == Phase.RUNNING and running.standings is None and 0 in running.answers

    board = svc.contests.board(arena["teacher"], c.id)
    assert [(s.entrant.name, s.solved) for s in board.standings] == [("Abebe", 1), ("Sara", 0)]
    assert board.problems[0].answered == 2

    clock.t += 20 * 60
    done = svc.contests.view(sara, c.id)
    assert done.phase == Phase.ENDED and done.standing.rank == 2 and len(done.standings) == 2
    again = svc.contests.answer(sara, c.id, 0, done.options(0).index(0))
    assert again.practice and again.correct
    svc.contests.answer(sara, c.id, 0, done.options(0).index(1))         # practice may be tried again
    assert svc.contests.board(arena["teacher"], c.id).standings[1].solved == 0


def test_an_exam_closes_the_rest_of_the_student_page_for_its_classes_and_for_anyone_without_a_class(svc, arena, clock):
    c = svc.contests.create(arena["teacher"], setting(arena, clock))
    abebe, kebede = arena["learners"]["Abebe"], arena["learners"]["Kebede"]
    assert svc.contests.exam_for(abebe) is None                            # not started yet
    clock.t += 601
    assert svc.contests.exam_for(abebe).id == c.id
    assert svc.contests.exam_for(kebede) is None                          # 7B carries on
    assert svc.contests.exam_for(None).id == c.id                         # no class: no way around it
    clock.t += 20 * 60
    assert svc.contests.exam_for(abebe) is None

    practice = svc.contests.create(arena["teacher"], setting(arena, clock, exam_mode=False))
    clock.t = practice.starts_at
    assert svc.contests.exam_for(abebe) is None


# ------------------------------------------------------------------ over HTTP

def test_an_exam_over_http_closes_study_routes_until_it_ends(client, admin_token):  # noqa: F811
    h = auth(admin_token)
    year = client.post("/api/school/years", headers=h, json={
        "ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30"}).json()["id"]
    a = client.post("/api/school/classes", headers=h, json={"academic_year_id": year, "grade": "7", "name": "A"}).json()["id"]
    client.post("/api/school/students/import?commit=true", headers=h, content="roster_no,full_name,class\n1,Abebe Kebede,7A\n".encode())
    [card] = client.post(f"/api/school/classes/{a}/cards", headers=h).json()["cards"]
    me = {"X-Student-Token": student_session(client, card)}
    ids = []
    for n in range(3):
        q = client.post("/api/school/question-bank/units/g7-math:u1/questions", headers=h, json={
            "question": f"What is {n} + {n}?", "options": [str(2 * n + k) for k in range(4)], "answer_index": 0}).json()
        client.post(f"/api/school/question-bank/questions/{q['id']}/review", headers=h, json={"approve": True})
        ids.append(q["id"])

    assert client.get("/api/sections/g7-math:u1:s1.1", headers=me).status_code == 200
    made = client.post("/api/school/contests", headers=h, json={
        "title": "Unit 1 test", "class_ids": [a], "question_ids": ids, "duration_minutes": 20, "starts_in_minutes": 0})
    assert made.status_code == 201, made.text
    cid = made.json()["id"]

    closed = client.get("/api/sections/g7-math:u1:s1.1", headers=me)
    assert closed.status_code == 409 and closed.json()["error"]["details"]["exam"] == cid
    assert client.post("/api/ask", headers=me, json={"question": "What is a set?"}).status_code == 409
    assert client.get("/api/sections/g7-math:u1:s1.1").status_code == 409            # no class: no way around it
    listing = client.get("/api/student/contests", headers=me).json()
    assert listing["exam"] == cid and listing["contests"][0]["phase"] == "running"

    page = client.get(f"/api/student/contests/{cid}", headers=me).json()
    assert len(page["problem_list"]) == 3 and "right" not in page["problem_list"][0]
    assert client.post(f"/api/student/contests/{cid}/answers", headers=me, json={"problem": 0, "choice": 2}).json() == {"answered": 2}
    assert client.post(f"/api/student/contests/{cid}/answers", headers=me, json={"problem": 0, "choice": 1}).status_code == 409

    board = client.get(f"/api/school/contests/{cid}", headers=h).json()
    assert board["standings"][0]["name"] == "Abebe Kebede" and board["problem_list"][0]["answered"] == 1
    assert client.post(f"/api/school/contests/{cid}/end", headers=h).json()["phase"] == "ended"

    assert client.get("/api/sections/g7-math:u1:s1.1", headers=me).status_code == 200
    done = client.get(f"/api/student/contests/{cid}", headers=me).json()
    first = done["problem_list"][0]
    assert first["answered"] == 2 and first["correct"] is (first["right"] == 2) and done["me"]["rank"] == 1
    practice = client.post(f"/api/student/contests/{cid}/answers", headers=me, json={"problem": 1, "choice": 0}).json()
    assert practice["correct"] is (practice["right"] == 0)
