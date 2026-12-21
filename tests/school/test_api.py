"""The school API over HTTP, wired exactly as in production."""

import pytest
from fastapi.testclient import TestClient

from studyassistant.app import create_app

PIN = "4321"


@pytest.fixture
def client(assistant, monkeypatch):
    # TestClient is not "the lab PC itself", so setup needs the PIN, like a remote device.
    monkeypatch.setenv("TEACHER_PIN", PIN)
    return TestClient(create_app(assistant, status=lambda: {"running": True}))


SETUP = {
    "school": {"name_en": "Bole Primary School", "school_type": "government", "region": "Addis Ababa"},
    "admin": {"full_name": "Almaz Tesfaye", "username": "almaz", "password": "director-pass"},
}


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_token(client) -> str:
    res = client.post("/api/setup", json=SETUP, headers={"X-Teacher-Pin": PIN})
    assert res.status_code == 201, res.text
    return res.json()["token"]


def test_setup_needs_the_lab_pc_or_the_pin_and_runs_once(client):
    assert client.get("/api/setup/status").json() == {"configured": False}
    res = client.post("/api/setup", json=SETUP)
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "permission_denied"
    assert client.post("/api/setup", json=SETUP, headers={"X-Teacher-Pin": PIN}).status_code == 201
    assert client.get("/api/setup/status").json() == {"configured": True}
    again = client.post("/api/setup", json=SETUP, headers={"X-Teacher-Pin": PIN})
    assert again.status_code == 409


def test_sign_in_and_me(client, admin_token):
    me = client.get("/api/auth/me", headers=auth(admin_token)).json()
    assert me["roles"] == ["admin"] and "staff.manage" in me["permissions"]
    assert client.get("/api/auth/me").status_code == 401
    bad = client.post("/api/auth/login", json={"username": "almaz", "password": "nope-nope"})
    assert bad.status_code == 401 and bad.json()["error"]["message"] == "Wrong username or password"
    token = client.post("/api/auth/login", json={"username": "almaz", "password": "director-pass"}).json()["token"]
    assert client.post("/api/auth/logout", headers=auth(token)).status_code == 204
    assert client.get("/api/auth/me", headers=auth(token)).status_code == 401


def test_full_school_setup_flow(client, admin_token):
    h = auth(admin_token)
    year = client.post("/api/school/years", headers=h, json={
        "ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30",
    }).json()
    assert year["label"] == "2019 E.C." and year["is_current"]
    assert year["starts_on"] == {"ec": "2019-01-01", "label_en": "Meskerem 1, 2019",
                                 "label_am": "መስከረም 1, 2019", "gregorian": "2026-09-11"}
    assert [t["name"] for t in year["terms"]] == ["Semester 1", "Semester 2"]

    maths = client.post("/api/school/subjects", headers=h, json={
        "code": "MATH", "name_en": "Mathematics", "name_am": "ሒሳብ", "book_ids": ["g7-math", "g8-math"],
    }).json()
    teacher = client.post("/api/school/staff", headers=h, json={
        "full_name": "Dawit Bekele", "username": "dawit", "password": "temporary1", "roles": ["teacher"],
    }).json()
    section = client.post("/api/school/classes", headers=h, json={
        "academic_year_id": year["id"], "grade": "8", "name": "B", "homeroom_staff_id": teacher["id"],
    }).json()
    assert section["label"] == "8B"
    assert client.get("/api/school/classes", headers=h).json()["classes"][0]["id"] == section["id"]
    res = client.post("/api/school/teaching", headers=h, json={
        "staff_id": teacher["id"], "class_section_id": section["id"], "subject_id": maths["id"],
    })
    assert res.status_code == 201

    # The teacher signs in and sees their own teaching load, but cannot manage staff.
    t = client.post("/api/auth/login", json={"username": "dawit", "password": "temporary1"}).json()
    assert t["staff"]["must_change_password"] is True
    th = auth(t["token"])
    mine = client.get(f"/api/school/teaching?staff_id={teacher['id']}", headers=th).json()["assignments"]
    assert len(mine) == 1
    assert client.get("/api/school/staff", headers=th).status_code == 403
    assert client.post("/api/school/subjects", headers=th, json={"code": "BIO", "name_en": "Biology"}).status_code == 403

    actions = [e["action"] for e in client.get("/api/school/audit", headers=h).json()["entries"]]
    assert {"school.setup", "year.created", "subject.created", "staff.created", "class.created",
            "teaching.assigned", "auth.login"} <= set(actions)


def test_validation_errors_have_one_shape(client, admin_token):
    h = auth(admin_token)
    res = client.post("/api/school/years", headers=h, json={"ec_year": 2019, "starts_on": "2019-13-07", "ends_on": "2019-10-30"})
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "validation_failed"
    res = client.post("/api/school/years", headers=h, json={"ec_year": 2018, "starts_on": "2019-01-01", "ends_on": "2019-10-30"})
    assert res.status_code == 422 and "must start in 2018" in res.json()["error"]["message"]


def test_school_settings_update(client, admin_token):
    h = auth(admin_token)
    res = client.patch("/api/school", headers=h, json={"student_mode": "signed_in", "woreda": "03"})
    assert res.status_code == 422 and "consent" in res.json()["error"]["message"]
    res = client.patch("/api/school", headers=h, json={
        "student_mode": "signed_in", "woreda": "03", "guardian_consent_confirmed": True})
    assert res.status_code == 200
    assert res.json()["settings"]["student_mode"] == "signed_in" and res.json()["woreda"] == "03"


def test_teacher_routes_accept_staff_accounts_and_the_legacy_pin(client, admin_token):
    h = auth(admin_token)
    assert client.get("/api/teacher/overview", headers=h).status_code == 200
    assert client.get("/api/teacher/overview", headers={"X-Teacher-Pin": PIN}).status_code == 200
    assert client.get("/api/teacher/overview").status_code == 401
    lab = client.post("/api/school/staff", headers=h, json={
        "full_name": "Lab Assistant", "username": "lab", "password": "temporary1", "roles": ["lab_coordinator"],
    })
    assert lab.status_code == 201
    lab_token = client.post("/api/auth/login", json={"username": "lab", "password": "temporary1"}).json()["token"]
    # Lab coordinators run the system; they do not see students' learning data.
    assert client.get("/api/teacher/overview", headers=auth(lab_token)).status_code == 403
    assert client.get("/api/health").json()["school_configured"] is True


# ------------------------------------------------------------------ students


def _school_with_classes(client, h) -> dict:
    year = client.post("/api/school/years", headers=h, json={
        "ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30"}).json()["id"]
    a = client.post("/api/school/classes", headers=h, json={"academic_year_id": year, "grade": "8", "name": "A"}).json()
    b = client.post("/api/school/classes", headers=h, json={"academic_year_id": year, "grade": "8", "name": "B"}).json()
    return {"8A": a["id"], "8B": b["id"]}


def test_roster_import_preview_commit_and_class_list(client, admin_token):
    h = auth(admin_token)
    classes = _school_with_classes(client, h)
    template = client.get("/api/school/students/template.csv", headers=h)
    assert template.status_code == 200 and template.text.startswith("roster_no,full_name")

    csv = "roster_no,full_name,sex,class\n1,Abebe Kebede,M,8A\n2,Sara Ali,F,8A\n1,Meron Haile,F,8B\n".encode()
    preview = client.post("/api/school/students/import", headers={**h, "Content-Type": "text/csv"}, content=csv)
    assert preview.status_code == 200, preview.text
    assert preview.json()["ok"] and preview.json()["created"] == 3 and not preview.json()["committed"]
    done = client.post("/api/school/students/import?commit=true", headers={**h, "Content-Type": "text/csv"}, content=csv)
    assert done.json()["committed"]

    listing = client.get(f"/api/school/classes/{classes['8A']}/students", headers=h).json()
    assert [s["full_name"] for s in listing["students"]] == ["Abebe Kebede", "Sara Ali"]
    bad = client.post("/api/school/students/import", headers=h, content=b"name\nAbebe\n")
    assert bad.status_code == 422 and bad.json()["error"]["details"]["missing"] == ["roster_no"]
    assert client.post("/api/school/students/import", content=csv).status_code == 401

    abebe = listing["students"][0]["id"]
    assert client.patch(f"/api/school/students/{abebe}", headers=h, json={"guardian_phone": "+251911234567"}).json()[
        "guardian_phone"] == "0911234567"
    moved = client.post(f"/api/school/students/{abebe}/transfer", headers=h, json={"class_id": classes["8B"]}).json()
    assert moved == {"class_id": classes["8B"], "roster_no": 2}
    assert client.post(f"/api/school/students/{abebe}/withdraw", headers=h).status_code == 204


def test_pin_cards_and_student_sign_in_over_http(client, admin_token):
    h = auth(admin_token)
    classes = _school_with_classes(client, h)
    client.post("/api/school/students/import?commit=true", headers=h,
                content="roster_no,full_name,class\n1,Abebe Kebede,8A\n".encode())

    assert client.get("/api/student/classes").json()["student_mode"] == "anonymous"
    cards = client.post(f"/api/school/classes/{classes['8A']}/pins", headers=h)
    assert cards.headers["cache-control"] == "no-store"
    [card] = cards.json()["cards"]
    assert client.get(f"/api/student/classes/{classes['8A']}/roster").status_code == 409

    client.patch("/api/school", headers=h, json={"student_mode": "signed_in", "guardian_consent_confirmed": True})
    listing = client.get("/api/student/classes").json()
    assert listing["student_mode"] == "signed_in" and [c["label"] for c in listing["classes"]] == ["8A", "8B"]
    roster = client.get(f"/api/student/classes/{classes['8A']}/roster").json()["students"]
    assert roster == [{"id": card["student_id"], "roster_no": 1, "full_name": "Abebe Kebede"}]  # no guardian data

    login = {"class_id": classes["8A"], "student_id": card["student_id"], "pin": card["pin"]}
    wrong = client.post("/api/student/login", json={**login, "pin": "0000" if card["pin"] != "0000" else "1111"})
    assert wrong.status_code == 401
    token = client.post("/api/student/login", json=login).json()["token"]
    me = client.get("/api/student/me", headers={"X-Student-Token": token}).json()
    assert me["student"]["full_name"] == "Abebe Kebede" and me["class"]["label"] == "8A"
    # A student token is not a staff token.
    assert client.get("/api/school/audit", headers=auth(token)).status_code == 401
    assert client.post("/api/student/logout", headers={"X-Student-Token": token}).status_code == 204
    assert client.get("/api/student/me", headers={"X-Student-Token": token}).status_code == 401


def test_student_classes_before_setup(client):
    assert client.get("/api/student/classes").json() == {"student_mode": "anonymous", "classes": []}


# ------------------------------------------------------------ class learning


def test_class_learning_from_teacher_to_student(client, admin_token, model, assistant):
    h = auth(admin_token)
    year = client.post("/api/school/years", headers=h, json={
        "ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30"}).json()["id"]
    a = client.post("/api/school/classes", headers=h, json={"academic_year_id": year, "grade": "7", "name": "A"}).json()["id"]
    b = client.post("/api/school/classes", headers=h, json={"academic_year_id": year, "grade": "7", "name": "B"}).json()["id"]
    client.post("/api/school/students/import?commit=true", headers=h, content="roster_no,full_name,class\n1,Abebe,7A\n".encode())
    client.patch("/api/school", headers=h, json={"student_mode": "signed_in", "guardian_consent_confirmed": True})
    [card] = client.post(f"/api/school/classes/{a}/pins", headers=h).json()["cards"]

    # The teacher hides Integers for 7A only, and sets work.
    units = client.get(f"/api/school/classes/{a}/units", headers=h).json()["units"]
    assert [u["id"] for u in units] == ["g7-math:u1", "g7-math:u2"]
    assert client.put(f"/api/school/classes/{a}/units/g7-math:u2", headers=h, json={"hidden": True}).json()["hidden"]
    read = client.post(f"/api/school/classes/{a}/assignments", headers=h, json={
        "kind": "section", "unit_id": "g7-math:u1", "section_id": "g7-math:u1:s1.2", "due_on": "2019-02-10"}).json()
    assert read["title"] == "Read 1.2 Relations among sets" and read["due_on"]["label_en"].startswith("Tikimt 10")
    quiz_body = {"kind": "quiz", "unit_id": "g7-math:u1"}
    assert client.post(f"/api/school/classes/{a}/assignments", headers=h, json=quiz_body).status_code == 409  # nothing approved yet
    bank = []
    for n in range(3):
        q = client.post("/api/school/question-bank/units/g7-math:u1/questions", headers=h, json={
            "question": f"Which is right for {n}?", "options": ["right", "wrong a", "wrong b", "wrong c"], "answer_index": 0}).json()
        client.post(f"/api/school/question-bank/questions/{q['id']}/review", headers=h, json={"approve": True})
        bank.append(q["id"])
    quiz_work = client.post(f"/api/school/classes/{a}/assignments", headers=h, json=quiz_body).json()

    # 7A sees only Sets; 7B still sees both.
    class_a = {"X-Class-Id": a}
    lib = client.get("/api/library", headers=class_a).json()["grades"][0]["units"]
    assert [u["id"] for u in lib] == ["g7-math:u1"]
    assert len(client.get("/api/library", headers={"X-Class-Id": b}).json()["grades"][0]["units"]) == 2
    assert client.post("/api/ask", headers=class_a, json={"unit_id": "g7-math:u2", "question": "What are integers?"}).status_code == 404
    assert client.get("/api/sections/g7-math:u2:s2.1", headers=class_a).status_code == 404
    assert client.get("/api/library", headers={"X-Class-Id": "nope"}).status_code == 404

    # A signed-in student does the work.
    token = client.post("/api/student/login", json={"class_id": a, "student_id": card["student_id"], "pin": card["pin"]}).json()["token"]
    me = {"X-Student-Token": token}
    home = client.get("/api/student/home", headers=me).json()
    assert home["signed_in"] and [w["status"]["done"] for w in home["assignments"]] == [False, False]
    assert client.post("/api/student/sections/g7-math:u1:s1.2/done", headers=me).status_code == 204
    client.post("/api/ask", headers=me, json={"unit_id": "g7-math:u1", "question": "What is a proper subset?"})
    quiz = client.post("/api/quizzes", headers=me, json={"unit_id": "g7-math:u1"}).json()
    answers = [next(i for i, o in enumerate(q["options"]) if o.startswith("right")) for q in quiz["questions"]]
    done = client.post(f"/api/quizzes/{quiz['quiz_id']}/submit", headers=me,
                       json={"answers": answers, "assignment_id": quiz_work["id"]})
    assert done.status_code == 200
    wrong = client.post(f"/api/quizzes/{quiz['quiz_id']}/submit", headers=me, json={"answers": answers, "assignment_id": read["id"]})
    assert wrong.status_code == 422

    home = client.get("/api/student/home", headers=me).json()
    assert [w["status"]["done"] for w in home["assignments"]] == [True, True]
    assert home["completed_sections"] == ["g7-math:u1:s1.2"]

    # The teacher sees it per student and per unit.
    progress = client.get(f"/api/school/classes/{a}/progress", headers=h).json()
    [abebe] = progress["students"]
    assert abebe["work"][quiz_work["id"]] == {"done": True, "best_score": 3, "total": 3}
    activity = client.get(f"/api/school/classes/{a}/activity", headers=h).json()["units"]
    sets = next(u for u in activity if u["id"] == "g7-math:u1")
    assert sets["questions"] == 1 and sets["quiz_attempts"] == 1 and sets["quiz_average"] == 100.0

    # Chosen exercises: the check itself records them for the work.
    exercise = {"question": "What is 6 × 7?", "label": "1.", "group": "Exercise 1.1", "context": "Work out.", "type": "open"}
    client.post(f"/api/school/classes/{a}/assignments", headers=h, json={
        "kind": "exercises", "unit_id": "g7-math:u1", "section_id": "g7-math:u1:s1.1", "exercises": [exercise]})
    work = next(w for w in client.get("/api/student/home", headers=me).json()["assignments"] if w["kind"] == "exercises")
    assert work["status"]["tried"] == 0 and work["exercises"] == [{**exercise, "options": [], "page": None, "tried": False}]
    answer = {"unit_id": "g7-math:u1", "section_id": "g7-math:u1:s1.1", "question": "What is 6 × 7?", "context": "Work out.", "answer": "42"}
    assert client.post("/api/check", headers=me, json=answer).json()["correct"]
    work = next(w for w in client.get("/api/student/home", headers=me).json()["assignments"] if w["kind"] == "exercises")
    assert work["status"]["done"] and work["status"]["right"] == 1 and work["exercises"][0]["tried"]

    # Too few approved questions left: the quiz waits for the teacher; the AI does not fill in.
    client.post(f"/api/school/question-bank/questions/{bank[0]}/review", headers=h, json={"approve": False})
    waiting = client.post("/api/quizzes", headers=me, json={"unit_id": "g7-math:u1"})
    assert waiting.status_code == 409 and "teacher" in waiting.json()["error"]["message"]

    # Staff can read a section of a hidden unit to choose from it.
    assert client.get("/api/sections/g7-math:u2:s2.1", headers={**h, **class_a}).status_code == 200

    # An expired or wrong student token is refused, so the page can ask to sign in again.
    assert client.get("/api/library", headers={"X-Student-Token": "bad"}).status_code == 401
    # Anonymous with no class: unchanged behaviour.
    assert len(client.get("/api/library").json()["grades"][0]["units"]) == 2


def test_question_bank_over_http_makes_instant_quizzes(client, admin_token, model, assistant):
    from tests.test_assistant import quiz_reply

    h = auth(admin_token)
    units = client.get("/api/school/question-bank/units", headers=h).json()["units"]
    assert units[0]["id"] == "g7-math:u1" and units[0]["counts"] == {"draft": 0, "approved": 0, "rejected": 0}

    # The AI writes drafts in the background.
    model.json_replies = [quiz_reply(4)]
    job = client.post("/api/school/question-bank/units/g7-math:u1/generate", headers=h, json={"count": 3})
    assert job.status_code == 202
    client.app.state.school.question_bank.ctx.jobs.wait()
    [job] = client.get("/api/school/question-bank/jobs", headers=h).json()["jobs"]
    assert job["state"] == "done", job
    listed = client.get("/api/school/question-bank/units/g7-math:u1/questions", headers=h).json()
    drafts = listed["questions"]
    assert len(drafts) == 3 and listed["unit"]["sections"]
    for q in drafts:
        res = client.post(f"/api/school/question-bank/questions/{q['id']}/review", headers=h, json={"approve": True})
        assert res.json()["status"] == "approved"

    # Students now get a quiz at once, without the model, and it is marked as usual.
    model.json_replies = []
    quiz = client.post("/api/quizzes", json={"unit_id": "g7-math:u1"}).json()
    assert quiz["from_bank"] and len(quiz["questions"]) == 3
    stored = assistant.db.get_quiz(quiz["quiz_id"])
    answers = [q["answer_index"] for q in stored["questions"]]
    result = client.post(f"/api/quizzes/{quiz['quiz_id']}/submit", json={"answers": answers}).json()
    assert result["score"] == 3

    bad = client.post("/api/school/question-bank/units/g7-math:u1/questions", headers=h,
                      json={"question": "Pick one", "options": ["a", "a", "b", "c"], "answer_index": 0})
    assert bad.status_code == 422
    assert client.get("/api/school/question-bank/units").status_code == 401


def test_marks_insights_and_system_over_http(client, admin_token):
    h = auth(admin_token)
    post = lambda url, body: client.post(f"/api/school{url}", headers=h, json=body).json()  # noqa: E731
    year = post("/years", {"ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30"})
    a = post("/classes", {"academic_year_id": year["id"], "grade": "7", "name": "A"})["id"]
    maths = post("/subjects", {"code": "MATH", "name_en": "Mathematics"})["id"]
    dawit = post("/staff", {"full_name": "Dawit Bekele", "username": "dawit", "password": "temporary1", "roles": ["teacher"]})["id"]
    assert client.post("/api/school/teaching", headers=h, json={"staff_id": dawit, "class_section_id": a, "subject_id": maths}).status_code == 201
    client.post("/api/school/students/import?commit=true", headers=h, content="roster_no,full_name,class\n1,አበበ ከበደ,7A\n2,Sara,7A\n".encode())
    term = year["terms"][0]["id"]
    plan = {"subject_id": maths, "grade": "7", "term_id": term, "components": [
        {"name": "Test", "weight": 40, "max_mark": 20}, {"name": "Final", "weight": 60, "max_mark": 100}]}
    comps = client.put("/api/school/gradebook/plan", headers=h, json=plan).json()["components"]

    t = auth(client.post("/api/auth/login", json={"username": "dawit", "password": "temporary1"}).json()["token"])
    url = f"/api/school/classes/{a}/marks/{maths}/{term}"
    [abebe, sara] = client.get(url, headers=t).json()["rows"]
    saved = client.put(url, headers=t, json={"marks": [{"student_id": sara["student_id"], "component_id": comps[0]["id"], "value": "15"}]}).json()
    assert saved["rows"][1]["total"] == 30.0 and saved["missing"] == 3
    assert client.put(url, headers=h, json={"marks": []}).status_code == 403
    book = client.get(f"{url}/export.xlsx", headers=t)
    assert book.headers["content-type"].endswith("sheet") and "attachment" in book.headers["content-disposition"]
    assert client.post(f"{url}/import", headers=t, content=book.content).json()["ok"]
    assert client.post(f"{url}/status", headers=t, json={"status": "submitted"}).json()["status"] == "submitted"
    assert client.get(f"/api/school/classes/{a}/results/{term}/export.xlsx", headers=h).status_code == 200

    assert client.get(f"/api/school/classes/{a}/insights?term_id={term}", headers=t).json()["students"] == 2
    assert client.get(f"/api/school/classes/{a}/insights?from=2019-13-99", headers=t).status_code == 422
    assert client.get(f"/api/school/classes/{a}/insights.xlsx", headers=t).status_code == 200
    assert client.get(f"/api/school/classes/{a}/live", headers=t).json()["signed_in"] is False
    assert client.get(f"/api/school/students/{sara['student_id']}/report", headers=t).json()["full_name"] == "Sara"
    assert client.get("/api/school/overview", headers=t).status_code == 403
    assert client.get("/api/school/overview", headers=h).json()["staff"][-1]["marks_entered"] == 1
    assert client.get("/api/school/students/counts", headers=h).json()["by_class"] == {a: 2}
    assert client.get("/api/school/exports/students.xlsx", headers=t).status_code == 200
    assert client.get("/api/school/exports/usage.csv", headers=h).text.startswith("\ufeffYear (E.C.),Grade")
    assert client.get("/api/system/health", headers=t).status_code == 403
    assert client.get("/api/system/health", headers=h).json()["items"][0]["state"] == "ok"
    assert client.get("/api/system/backups/..%2Fassistant.db/download", headers=h).status_code == 404
    assert client.post("/api/system/restore-file", headers=h, content=b"junk").status_code == 422
    assert client.post("/api/system/restore-first", content=b"junk").status_code == 403

    cards = client.post(f"/api/school/classes/{a}/pins", headers=h, json={"address": "http://192.168.1.10:8000", "student_ids": [sara["student_id"]]})
    assert len(cards.json()["cards"]) == 1 and cards.json()["cards"][0]["qr"][0].startswith("1111111")
    assert client.post(f"/api/school/classes/{a}/pins", headers=h, json={"address": "javascript:alert(1)"}).status_code == 422
    assert client.delete(f"/api/school/students/{sara['student_id']}", headers=t).status_code == 403
    assert client.delete(f"/api/school/students/{sara['student_id']}", headers=h).status_code == 204


def test_answer_keys_record_who_set_them(client, admin_token):
    from tests.test_practice import OPTIONS, QUESTION, UNIT

    h = auth(admin_token)
    client.put("/api/teacher/answer-keys", headers=h, json={"unit_id": UNIT, "question": QUESTION, "options": OPTIONS, "answer_index": 1})
    [key] = client.get(f"/api/teacher/answer-keys/{UNIT}", headers=h).json()["keys"]
    assert key["set_by"] == "Almaz Tesfaye" and key["updated_at"] > 0
    assert client.get("/api/school/audit", headers=h).json()["entries"][0]["action"] == "answer_key.set"
