"""The mastery grid: levels from pooled evidence, and every student against every unit."""

import pytest

from studyassistant.application.school.learning import AssignmentInput
from studyassistant.application.school.students import Learner
from studyassistant.db import Database
from studyassistant.domain.errors import NotFound, PermissionDenied, ValidationFailed
from studyassistant.domain.school.mastery import Evidence, Level
from studyassistant.domain.school.peer_groups import Ranked, make_groups
from studyassistant.infrastructure.school.repositories import SqlLearningRepository

from .test_api import admin_token, auth, client  # noqa: F401 (fixtures)
from .test_learning import approve_questions, school, svc  # noqa: F401 (fixtures)

S1 = "g7:u1:s1.1"


def test_levels_need_enough_answers_and_reading_alone_is_a_start():
    assert Evidence().level == Level.NOT_STARTED
    assert Evidence(sections_read=2, sections=4).level == Level.STARTED
    assert Evidence(quiz_right=2, quiz_total=2).level == Level.STARTED              # too few answers to judge
    assert Evidence(quiz_right=1, quiz_total=4).level == Level.STRUGGLING
    assert Evidence(quiz_right=4, quiz_total=4).level == Level.PRACTISING           # right, but only 4 answers
    assert Evidence(quiz_right=4, quiz_total=5).level == Level.MASTERED
    pooled = Evidence(quiz_right=5, quiz_total=6, exercises_right=1, exercises_tried=4, contest_right=2, contest_answered=2)
    assert (pooled.right, pooled.answered, pooled.level) == (8, 12, Level.PRACTISING)


@pytest.fixture
def worked(svc, school, engine):  # noqa: F811
    db, a = Database(engine), school["7A"].id
    abebe, sara = school["abebe"].id, school["sara"].id
    db.save_quiz("q1", "g7:u1", "en", [])
    db.log_attempt("q1", 2, 6, class_section_id=a, student_id=sara)
    db.log_attempt("q1", 6, 6, class_section_id=a, student_id=sara)          # the best attempt counts
    for n in range(4):
        db.log_exercise("g7:u1", n < 1, class_section_id=a, student_id=abebe, section_id=S1, exercise_key=f"k{n}")
    db.log_exercise("g7:u1", True, class_section_id=a, student_id=abebe, section_id=S1, exercise_key="k1")  # right on a retry
    db.log_exercise("g7:u2", True, class_section_id=a, student_id=None, section_id=None, exercise_key="anon")
    engine.execute("INSERT INTO section_progress VALUES (?, ?, 'g7:u2', ?, 0)", (abebe, "g7:u2:s2.1", a))
    return school


def test_the_grid_pools_each_students_work_per_unit(svc, worked):
    grid = svc.mastery.grid(worked["teacher"], worked["7A"].id)
    assert [u.id for u in grid.units][:2] == ["g7:u1", "g7:u2"]
    rows = {r.enrolled.student.full_name: r for r in grid.rows}
    sara, abebe = rows["Sara"].cells, rows["Abebe"].cells
    assert (sara[0].quiz_right, sara[0].quiz_total, sara[0].level) == (6, 6, Level.MASTERED)
    assert (abebe[0].exercises_right, abebe[0].exercises_tried, abebe[0].level) == (2, 4, Level.PRACTISING)
    assert abebe[1].level == Level.STARTED and abebe[1].sections_read == 1
    assert sara[1].level == Level.NOT_STARTED
    assert grid.unit_counts(0)[Level.MASTERED] == 1 and grid.unit_counts(1)[Level.NOT_STARTED] == 1


def test_answers_the_app_could_not_judge_do_not_count_as_wrong(svc, worked, engine):
    db, a, abebe = Database(engine), worked["7A"].id, worked["abebe"].id
    repo = SqlLearningRepository(engine)
    for key in ("k0", "k2", "typed1", "typed2", "typed3"):   # also after a right (k0) and a wrong (k2) answer
        db.log_exercise("g7:u1", None, class_section_id=a, student_id=abebe, section_id=S1, exercise_key=key)
    assert repo.exercise_tallies(a)[(abebe, "g7:u1")] == (2, 4)
    assert repo.exercise_tallies_of([abebe])[(abebe, "g7:u1")] == (2, 4)


def test_only_teachers_of_the_class_see_its_grid(svc, worked):
    other = svc.staff.create(worked["admin"], "Hana Girma", "hana", "temporary1", ["teacher"])
    with pytest.raises(PermissionDenied):
        svc.mastery.grid(other, worked["7A"].id)
    assert svc.mastery.grid(worked["admin"], worked["7A"].id).rows


def test_grid_over_http(client, admin_token):  # noqa: F811
    h = auth(admin_token)
    year = client.post("/api/school/years", headers=h, json={
        "ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30"}).json()["id"]
    a = client.post("/api/school/classes", headers=h, json={"academic_year_id": year, "grade": "7", "name": "A"}).json()["id"]
    client.post("/api/school/students/import?commit=true", headers=h, content="roster_no,full_name,class\n1,Abebe Kebede,7A\n".encode())
    res = client.get(f"/api/school/classes/{a}/mastery", headers=h)
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["students"][0]["full_name"] == "Abebe Kebede"
    assert len(body["students"][0]["cells"]) == len(body["units"]) and body["units"][0]["counts"]["not_started"] == 1


# ------------------------------------------------- acting on the grid

def test_practice_for_a_few_students_reaches_only_them_and_never_counts_for_marks(svc, worked):
    teacher, a = worked["teacher"], worked["7A"].id
    sara, abebe = worked["sara"].id, worked["abebe"].id
    approve_questions(svc, worked["admin"])
    practice = svc.learning.create_assignment(teacher, a, AssignmentInput("quiz", "g7:u1", student_ids=(abebe,)))
    whole = svc.learning.create_assignment(teacher, a, AssignmentInput("section", "g7:u1", section_id=S1))
    stored = {w.assignment.id: w.assignment for w in svc.learning.assignments(teacher, a)}
    assert practice.student_ids == (abebe,) and stored[practice.id].student_ids == (abebe,) and stored[whole.id].student_ids == ()

    seen = lambda sid: {w.assignment.id for w in svc.learning.student_home(Learner(a, sid))}  # noqa: E731
    assert seen(abebe) == {practice.id, whole.id}
    assert seen(sara) == {whole.id}
    assert seen(None) == {whole.id}                         # a shared computer sees class work only
    with pytest.raises(NotFound):
        svc.learning.assignment_for(Learner(a, sara), practice.id)

    progress = svc.learning.class_progress(teacher, a)
    assert (sara, practice.id) not in progress.status and (abebe, practice.id) in progress.status
    with pytest.raises(ValidationFailed):
        svc.learning.create_assignment(teacher, a, AssignmentInput("quiz", "g7:u1", student_ids=("someone-else",)))


def test_groups_mix_the_class_with_the_strongest_leading():
    ranked = [Ranked(f"s{n}", (0, n / 20, n)) for n in range(14)]       # s13 strongest
    groups = make_groups(ranked)
    assert [leader for leader, _ in groups] == ["s13", "s12", "s11"]
    assert sorted(len(m) for _, m in groups) == [3, 4, 4]
    assert groups[2][1][0] == "s10"                                      # the weakest leader gets the next strongest
    assert sorted(s for _, m in groups for s in m) == sorted(f"s{n}" for n in range(11))
    assert make_groups(ranked[:1]) == []


def test_teachers_make_and_adjust_groups_and_students_see_theirs(svc, worked):
    teacher, a = worked["teacher"], worked["7A"].id
    sara, abebe = worked["sara"].id, worked["abebe"].id
    [group] = svc.peer_groups.make(teacher, a)
    assert group.leader_id == sara and set(group.member_ids) == {sara, abebe}   # Sara has mastered Unit 1

    section, views, unplaced = svc.peer_groups.groups(teacher, a)
    assert views[0].leader.enrolled.student.id == sara and [m.enrolled.student.id for m in views[0].members] == [abebe]
    assert unplaced == []

    lead = svc.peer_groups.mine(Learner(a, sara))
    assert lead.is_leader and [m.enrolled.student.full_name for m in lead.members] == ["Abebe"]
    member = svc.peer_groups.mine(Learner(a, abebe))
    assert not member.is_leader and member.leader_name == "Sara" and member.members[0].struggling == []
    assert svc.peer_groups.mine(Learner(a)) is None

    svc.peer_groups.set_leader(teacher, a, group.id, abebe)
    assert svc.peer_groups.mine(Learner(a, abebe)).is_leader
    with pytest.raises(ValidationFailed):
        svc.peer_groups.set_leader(teacher, a, group.id, "nobody")
    other = svc.staff.create(worked["admin"], "Hana Girma", "hana", "temporary1", ["teacher"])
    with pytest.raises(PermissionDenied):
        svc.peer_groups.make(other, a)
    svc.peer_groups.clear(teacher, a)
    assert svc.peer_groups.groups(teacher, a)[1] == []


def test_groups_over_http(client, admin_token):  # noqa: F811
    h = auth(admin_token)
    year = client.post("/api/school/years", headers=h, json={
        "ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30"}).json()["id"]
    a = client.post("/api/school/classes", headers=h, json={"academic_year_id": year, "grade": "7", "name": "A"}).json()["id"]
    roster = "roster_no,full_name,class\n" + "".join(f"{n},Student {n},7A\n" for n in range(1, 8))
    client.post("/api/school/students/import?commit=true", headers=h, content=roster.encode())
    made = client.post(f"/api/school/classes/{a}/peer-groups", headers=h, json={"size": 6}).json()
    assert len(made["groups"]) == 2 and made["unplaced"] == []
    g1, g2 = made["groups"]
    moved = client.post(f"/api/school/classes/{a}/peer-groups/move", headers=h,
                        json={"student_id": g1["members"][0]["id"], "group_id": g2["id"]}).json()
    assert len(moved["groups"][1]["members"]) == len(g2["members"]) + 1
    assert client.delete(f"/api/school/classes/{a}/peer-groups", headers=h).status_code == 204


def test_class_progress_over_http_with_practice_for_some(client, admin_token):  # noqa: F811
    h = auth(admin_token)
    year = client.post("/api/school/years", headers=h, json={
        "ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30"}).json()["id"]
    a = client.post("/api/school/classes", headers=h, json={"academic_year_id": year, "grade": "7", "name": "A"}).json()["id"]
    client.post("/api/school/students/import?commit=true", headers=h, content="roster_no,full_name,class\n1,Abebe,7A\n2,Sara,7A\n".encode())
    students = client.get(f"/api/school/classes/{a}/students", headers=h).json()["students"]
    made = client.post(f"/api/school/classes/{a}/assignments", headers=h, json={
        "kind": "section", "unit_id": "g7-math:u1", "section_id": "g7-math:u1:s1.1", "student_ids": [students[0]["id"]]})
    assert made.status_code == 201, made.text
    res = client.get(f"/api/school/classes/{a}/progress", headers=h)
    assert res.status_code == 200, res.text
    work = {s["full_name"]: s["work"][made.json()["id"]] for s in res.json()["students"]}
    assert work["Abebe"] is not None and work["Sara"] is None


def test_a_wrong_from_the_ai_alone_does_not_count(svc, worked, engine):
    db, a, abebe = Database(engine), worked["7A"].id, worked["abebe"].id
    repo = SqlLearningRepository(engine)
    log = lambda key, ok, by: db.log_exercise(  # noqa: E731
        "g7:u1", ok, class_section_id=a, student_id=abebe, section_id=S1, exercise_key=key, checked_by=by)
    log("ai-wrong", False, "model")
    assert repo.exercise_tallies(a)[(abebe, "g7:u1")] == (2, 4)
    log("ai-right", True, "model")
    log("sure-wrong", False, "calculator")
    log("key-wrong", False, "teacher")
    assert repo.exercise_tallies(a)[(abebe, "g7:u1")] == (3, 7)
    assert repo.exercise_tallies_of([abebe])[(abebe, "g7:u1")] == (3, 7)
