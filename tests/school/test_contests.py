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
    assert len(svc.contests.board(teacher, c.id).not_started) == 2

    svc.contests.delete(teacher, c.id)                                    # not started: may be taken back
    assert svc.contests.list(teacher) == []

    c = svc.contests.create(teacher, setting(arena, clock))
    clock.t += 601
    with pytest.raises(Conflict):
        svc.contests.delete(teacher, c.id)
    svc.contests.end_now(arena["admin"], c.id)
    assert svc.contests.board(teacher, c.id).phase == Phase.ENDED


def test_students_answer_see_verdicts_after_the_end_and_may_practise(svc, arena, clock):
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
    again = svc.contests.answer(sara, c.id, 0, done.options(0).index(0), practice=True)
    assert again.practice and again.correct
    svc.contests.answer(sara, c.id, 0, done.options(0).index(1), practice=True)         # practice may be tried again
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
    assert client.post(f"/api/student/contests/{cid}/answers", headers=me, json={"problem": 0, "choice": 1}).json() == {"answered": 1}

    board = client.get(f"/api/school/contests/{cid}", headers=h).json()
    assert board["standings"][0]["name"] == "Abebe Kebede" and board["problem_list"][0]["answered"] == 1
    assert client.post(f"/api/school/contests/{cid}/end", headers=h).json()["phase"] == "ended"

    assert client.get("/api/sections/g7-math:u1:s1.1", headers=me).status_code == 200
    done = client.get(f"/api/student/contests/{cid}", headers=me).json()
    first = done["problem_list"][0]
    assert first["answered"] == 1 and first["correct"] is (first["right"] == 1) and done["me"]["rank"] == 1
    practice = client.post(f"/api/student/contests/{cid}/answers", headers=me, json={"problem": 1, "choice": 0, "practice": True}).json()
    assert practice["correct"] is (practice["right"] == 0)


# --------------------------------------------------- changing answers, handing in

def shown(svc, learner, contest_id, problem_no, original):
    """Where this student sees the option that is ``original`` in the problem (0 is the right one here)."""
    return option_order(contest_id, learner.student_id, problem_no).index(original)


@pytest.fixture
def running(svc, arena, clock):
    """A running exam with three problems, and Abebe's and Sara's sessions."""
    c = svc.contests.create(arena["teacher"], setting(arena, clock))
    clock.t = c.starts_at
    return {**arena, "contest": c, "abebe": arena["learners"]["Abebe"], "sara": arena["learners"]["Sara"]}


def test_an_answer_may_change_and_the_time_is_that_of_the_last_real_change(svc, running, clock):
    c, abebe, teacher = running["contest"], running["abebe"], running["teacher"]
    right, wrong = (shown(svc, abebe, c.id, 0, n) for n in (0, 1))

    def row():
        s = svc.contests.board(teacher, c.id).standings[0]
        return s.solved, s.answered, s.penalty_minutes

    clock.t += 2 * 60
    svc.contests.answer(abebe, c.id, 0, right)
    assert row() == (1, 1, 2)
    clock.t += 3 * 60
    svc.contests.answer(abebe, c.id, 0, right)                            # the same again: nothing changed
    assert row() == (1, 1, 2)
    svc.contests.answer(abebe, c.id, 0, wrong)
    assert row() == (0, 1, 0)
    clock.t += 60
    svc.contests.answer(abebe, c.id, 0, right)                            # back to the right one, at 6 minutes
    assert row() == (1, 1, 6)

    clock.t = c.ends_at
    with pytest.raises(Conflict, match="time is up"):                     # too late: refused, not taken as practice
        svc.contests.answer(abebe, c.id, 0, wrong)
    svc.contests.answer(abebe, c.id, 0, wrong, practice=True)
    assert row() == (1, 1, 6) and svc.contests.view(abebe, c.id).practice.keys() == {0}


def test_handing_in_closes_the_answers_until_the_teacher_lets_the_student_continue(svc, running, clock):
    c, abebe, sara, teacher = (running[k] for k in ("contest", "abebe", "sara", "teacher"))
    svc.contests.answer(abebe, c.id, 0, 0)
    with pytest.raises(Conflict, match="Practice opens"):
        svc.contests.answer(abebe, c.id, 1, 0, practice=True)
    assert svc.contests.finished(abebe) == set()
    clock.t += 60
    svc.contests.finish(abebe, c.id)                                      # with two problems left blank
    handed_in = svc.contests.view(abebe, c.id).entry.finished_at
    clock.t += 60
    svc.contests.finish(abebe, c.id)                                      # pressed again: the first time counts
    assert handed_in == clock.t - 60 == svc.contests.view(abebe, c.id).entry.finished_at
    with pytest.raises(Conflict, match="handed in"):
        svc.contests.answer(abebe, c.id, 1, 0)

    board = svc.contests.board(teacher, c.id)
    assert [e.name for e in board.not_started] == ["Sara"]
    assert board.entries[abebe.student_id].finished_at == handed_in and board.standings[0].answered == 1
    with pytest.raises(NotFound):
        svc.contests.reopen(teacher, c.id, sara.student_id)               # has not handed in
    other = svc.staff.create(running["admin"], "Tigist Haile", "tigist", "temporary1", ["teacher"])
    with pytest.raises((PermissionDenied, NotFound)):
        svc.contests.reopen(other, c.id, abebe.student_id)

    svc.contests.reopen(teacher, c.id, abebe.student_id)
    svc.contests.answer(abebe, c.id, 1, 0)
    assert svc.contests.finished(abebe) == set()
    assert any(e.action == "contest.reopened" for e in svc.audit.recent(running["admin"]))

    svc.contests.finish(abebe, c.id)
    svc.contests.finish(sara, c.id)
    assert svc.contests.board(teacher, c.id).phase == Phase.RUNNING       # everyone is done: the teacher ends it
    clock.t = c.ends_at
    for act in (lambda: svc.contests.finish(abebe, c.id), lambda: svc.contests.reopen(teacher, c.id, abebe.student_id)):
        with pytest.raises(Conflict):
            act()


def test_an_exam_stays_closed_for_a_student_who_handed_in(svc, running, clock):
    c, abebe = running["contest"], running["abebe"]
    svc.contests.finish(abebe, c.id)
    assert svc.contests.exam_for(abebe).id == c.id
    second = svc.contests.create(running["teacher"], setting(running, clock, starts_at=clock.now()))
    assert svc.contests.exam_for(abebe).id == second.id                    # two at once: the one still to do


def test_nothing_tells_which_answers_are_right_before_the_end(svc, running, clock):
    c, abebe = running["contest"], running["abebe"]
    svc.contests.answer(abebe, c.id, 0, shown(svc, abebe, c.id, 0, 0))
    svc.contests.finish(abebe, c.id)
    view = svc.contests.view(abebe, c.id)
    assert view.standing is None and view.standings is None

    section = running["7A"].id

    def answered():
        row = next(r for r in svc.mastery.build(section).rows if r.enrolled.student.id == abebe.student_id)
        ready = svc.readiness._readiness([abebe.student_id], svc.readiness.exam_units())[abebe.student_id]
        return sum(e.contest_answered for e in row.cells), sum(u.evidence.contest_answered for u in ready.units)

    assert answered() == (0, 0)
    clock.t = c.ends_at
    assert answered() == (1, 1)


def test_every_contest_a_student_entered_stays_open_to_them(svc, running, clock):
    c, abebe, admin = running["contest"], running["abebe"], running["admin"]
    svc.contests.answer(abebe, c.id, 0, 0)
    clock.t = c.ends_at
    svc.students.transfer(admin, abebe.student_id, running["7B"].id)
    moved = Learner(running["7B"].id, abebe.student_id)
    assert [x.id for x, _ in svc.contests.for_learner(moved)] == [c.id]
    clock.t += 200 * 86400                                                 # not in the short list any more
    assert svc.contests.for_learner(moved) == []
    assert svc.contests.view(moved, c.id).standing.answered == 1

    sara = svc.contests.view(running["sara"], c.id)                       # did not take part: may still practise
    assert sara.entry is None and sara.standing is None
    assert svc.contests.answer(running["sara"], c.id, 0, 0, practice=True).practice
    kebede = running["learners"]["Kebede"]
    with pytest.raises(NotFound):
        svc.contests.view(kebede, c.id)


def test_past_contests_are_closed_while_an_exam_runs(svc, running, clock):
    old, abebe = running["contest"], running["abebe"]
    clock.t = old.ends_at
    exam = svc.contests.create(running["teacher"], setting(running, clock, starts_at=clock.now()))
    svc.contests.finish(abebe, exam.id)                                   # handing in does not open them
    for act in (lambda: svc.contests.view(abebe, old.id), lambda: svc.contests.answer(abebe, old.id, 0, 0, practice=True)):
        with pytest.raises(Conflict) as refused:
            act()
        assert refused.value.details["exam"] == exam.id
    clock.t = exam.ends_at
    assert svc.contests.view(abebe, old.id).phase == Phase.ENDED


@pytest.fixture
def exam_day(client, admin_token):  # noqa: F811
    """Over HTTP: two students of 7A, one of 7B, and a function that starts an exam for 7A."""
    h = auth(admin_token)
    year = client.post("/api/school/years", headers=h, json={
        "ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30"}).json()["id"]
    a, b = (client.post("/api/school/classes", headers=h, json={"academic_year_id": year, "grade": "7", "name": n}).json()["id"]
            for n in "AB")
    client.post("/api/school/students/import?commit=true", headers=h,
                content="roster_no,full_name,class\n1,Abebe Kebede,7A\n2,Sara Ali,7A\n1,Liya Haile,7B\n".encode())
    me = {}
    for class_id in (a, b):
        for card in client.post(f"/api/school/classes/{class_id}/cards", headers=h).json()["cards"]:
            me[card["full_name"].split()[0]] = {"X-Student-Token": student_session(client, card)}
    ids = []
    for n in range(3):
        q = client.post("/api/school/question-bank/units/g7-math:u1/questions", headers=h, json={
            "question": f"What is {n} + {n}?", "options": [str(2 * n + k) for k in range(4)], "answer_index": 0}).json()
        client.post(f"/api/school/question-bank/questions/{q['id']}/review", headers=h, json={"approve": True})
        ids.append(q["id"])

    def start() -> str:
        return client.post("/api/school/contests", headers=h, json={"title": "Unit 1 test", "class_ids": [a],
                           "question_ids": ids, "duration_minutes": 20, "starts_in_minutes": 0}).json()["id"]
    return {"staff": h, "me": me, "start": start}


def test_handing_in_over_http_gives_nothing_away(client, exam_day):  # noqa: F811
    cid, abebe, staff = exam_day["start"](), exam_day["me"]["Abebe"], exam_day["staff"]
    url = f"/api/student/contests/{cid}"
    client.post(f"{url}/answers", headers=abebe, json={"problem": 0, "choice": 1})
    done = client.post(f"{url}/finish", headers=abebe)
    assert done.status_code == 200, done.text
    for page in (done.json(), client.get(url, headers=abebe).json()):
        assert page["finished"] and page["answered"] == 1 and page["problem_list"] == [] and len(page["ends_clock"]) == 5
        assert not {"me", "standings"} & page.keys()
    listed = client.get("/api/student/contests", headers=abebe).json()
    assert listed["exam"] == cid and listed["contests"][0]["finished"] is True
    assert not {"solved", "score", "right"} & listed["contests"][0].keys()
    late = client.post(f"{url}/answers", headers=abebe, json={"problem": 1, "choice": 1})
    assert late.status_code == 409 and "handed in" in late.json()["error"]["message"]
    assert client.get("/api/sections/g7-math:u1:s1.1", headers=abebe).status_code == 409     # still an exam

    board = client.get(f"/api/school/contests/{cid}", headers=staff).json()
    assert board["students"] == 2 and [x["name"] for x in board["not_started"]] == ["Sara Ali"]
    [row] = board["standings"]
    assert row["finished_at"] and board["can_manage"]
    again = f"/api/school/contests/{cid}/students/{row['student_id']}/reopen"
    assert client.post(again, headers=abebe).status_code == 401
    assert client.post(again, headers=staff).json()["standings"][0]["finished_at"] is None
    assert client.post(f"{url}/answers", headers=abebe, json={"problem": 1, "choice": 1}).status_code == 200


@pytest.fixture
def textbook(tmp_path, monkeypatch):
    """A textbook PDF on the school's computer (asked for before ``client``, which reads the settings)."""
    (tmp_path / "book.pdf").write_bytes(b"%PDF-1.4 test")
    (tmp_path / "books.json").write_text('{"books": [{"id": "g7-math", "file": "book.pdf"}]}')
    monkeypatch.setenv("TEXTBOOKS_DIR", str(tmp_path))
    monkeypatch.setenv("BOOKS_FILE", str(tmp_path / "books.json"))


def test_the_textbook_pdf_is_closed_during_an_exam(textbook, client, exam_day):  # noqa: F811
    def link(headers):
        return client.get("/api/library", headers=headers).json()["grades"][0]["units"][0]["pdf"]["url"]

    def opens(url):
        return client.get(url).status_code

    me = exam_day["me"]
    links = {name: link(me[name]) for name in ("Abebe", "Liya")}          # copied before the exam
    assert "ticket=" in links["Abebe"] and me["Abebe"]["X-Student-Token"] not in links["Abebe"]
    assert [opens(links["Abebe"]), opens(link({}))] == [200, 200]
    assert client.get(links["Abebe"]).headers["cache-control"] == "no-cache"

    cid = exam_day["start"]()
    refused = client.get(links["Abebe"])
    assert refused.status_code == 409 and refused.json()["error"]["details"]["exam"] == cid
    assert opens(link({})) == opens("/api/books/g7-math/pdf?ticket=made-up") == 409    # no way around it
    assert opens(links["Liya"]) == 200                                    # 7B has no exam
    client.post("/api/student/logout", headers=me["Liya"])
    assert opens(links["Liya"]) == 409                                    # her address is of no use after she signs out

    client.post(f"/api/student/contests/{cid}/finish", headers=me["Abebe"])
    assert opens(links["Abebe"]) == 409
    client.post(f"/api/school/contests/{cid}/end", headers=exam_day["staff"])
    assert opens(links["Abebe"]) == 200
