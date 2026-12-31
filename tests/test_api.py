import json

import pytest
from fastapi.testclient import TestClient

from studyassistant.app import create_app

from .test_assistant import quiz_reply, summary_replies


@pytest.fixture
def client(assistant, monkeypatch):
    monkeypatch.delenv("TEACHER_PIN", raising=False)
    return TestClient(create_app(assistant, status=lambda: {"running": True}))


def ndjson(response) -> list[dict]:
    return [json.loads(line) for line in response.text.splitlines() if line.strip()]


def test_library_lists_grades_units_sections(client):
    data = client.get("/api/library").json()
    [grade7] = data["grades"]
    assert grade7["grade"] == 7
    assert [u["id"] for u in grade7["units"]] == ["g7-math:u1", "g7-math:u2"]
    assert grade7["units"][0]["sections"][0]["pages"] == "pp. 1–3"


def test_section_text_has_page_numbers(client):
    sec = client.get("/api/sections/g7-math:u1:s1.1").json()
    assert [p["page"] for p in sec["pages"]] == [1, 2]
    assert client.get("/api/sections/g7-math:u1:s9.9").status_code == 404


def test_ask_streams_ndjson(client):
    res = client.post("/api/ask", json={"unit_id": "g7-math:u1", "question": "What is a proper subset?"})
    assert res.headers["content-type"].startswith("application/x-ndjson")
    events = ndjson(res)
    assert events[0]["type"] == "sources" and events[0]["sources"]
    assert events[-1] == {"type": "done", "answered": True}
    assert client.post("/api/ask", json={"unit_id": "zzz", "question": "hi there"}).status_code == 404


def test_summary_endpoint(client, model):
    model.json_replies = summary_replies()
    res = client.get("/api/units/g7-math:u1/summary?language=en")
    assert res.status_code == 200
    assert res.json()["topics"][0]["pages"] == "pp. 1–3"


def test_quiz_flow_and_teacher_stats(client, model):
    model.json_replies = [quiz_reply(5)]
    quiz = client.post("/api/quizzes", json={"unit_id": "g7-math:u1"}).json()
    answers = [next(i for i, o in enumerate(q["options"]) if o.startswith("right")) for q in quiz["questions"]]
    result = client.post(f"/api/quizzes/{quiz['quiz_id']}/submit", json={"answers": answers}).json()
    assert result["score"] == 5

    client.post("/api/ask", json={"unit_id": "g7-math:u1", "question": "What is a proper subset?"})
    client.post("/api/ask", json={"unit_id": "g7-math:u1", "question": "what is a proper subset? "})
    overview = client.get("/api/teacher/overview").json()
    unit = next(u for u in overview["units"] if u["id"] == "g7-math:u1")
    assert unit["quiz_average"] == 100.0
    assert unit["questions"] == 2
    assert unit["top_questions"][0]["count"] == 2


def test_teacher_can_hide_a_unit(client):
    assert client.post("/api/teacher/visibility", json={"unit_id": "g7-math:u2", "hidden": True}).status_code == 200
    units = client.get("/api/library").json()["grades"][0]["units"]
    assert [u["id"] for u in units] == ["g7-math:u1"]
    assert client.get("/api/library?include_hidden=true").json()["grades"][0]["units"][1]["hidden"] is True
    assert client.post("/api/ask", json={"unit_id": "g7-math:u2", "question": "What are integers?"}).status_code == 404


def test_teacher_pin(assistant, monkeypatch):
    monkeypatch.setenv("TEACHER_PIN", "4321")
    client = TestClient(create_app(assistant, status=lambda: None))
    assert client.get("/api/teacher/overview").status_code == 401
    assert client.get("/api/teacher/overview", headers={"X-Teacher-Pin": "4321"}).status_code == 200
    assert client.get("/api/library").status_code == 200  # students need no PIN


def test_home_page_is_served(client):
    res = client.get("/")
    assert res.status_code == 200 and "Study Assistant" in res.text
    assert client.get("/static/vendor/mermaid.min.js").status_code == 200


def test_security_headers(client):
    page = client.get("/")
    assert "script-src 'self'" in page.headers["content-security-policy"]
    assert page.headers["x-frame-options"] == "SAMEORIGIN" and page.headers["x-content-type-options"] == "nosniff"
    api = client.get("/api/health")
    assert api.headers["referrer-policy"] == "no-referrer" and "content-security-policy" not in api.headers
    assert client.get("/api/docs").status_code == 404 and client.get("/openapi.json").status_code == 404
    script = client.get("/static/app.js")
    assert script.headers["cache-control"] == "no-cache" and "etag" in script.headers
    assert client.get("/static/app.js", headers={"If-None-Match": script.headers["etag"]}).status_code == 304


def test_textbook_pdf_is_served_when_present(assistant, monkeypatch, tmp_path):
    (tmp_path / "book.pdf").write_bytes(b"%PDF-1.4 test")
    (tmp_path / "books.json").write_text(
        '{"books": [{"id": "g7-math", "file": "book.pdf", "page_offset": 6},'
        ' {"id": "missing", "file": "nope.pdf"}, {"id": "outside", "file": "../books.json"}]}'
    )
    monkeypatch.setenv("TEXTBOOKS_DIR", str(tmp_path))
    monkeypatch.setenv("BOOKS_FILE", str(tmp_path / "books.json"))
    client = TestClient(create_app(assistant))

    res = client.get("/api/books/g7-math/pdf")
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    assert client.get("/api/books/missing/pdf").status_code == 404
    assert client.get("/api/books/outside/pdf").status_code == 404

    unit = client.get("/api/library").json()["grades"][0]["units"][0]
    assert unit["pdf"] == {"url": "/api/books/g7-math/pdf", "page_offset": 6}
    assert unit["sections"][0]["first_page"] == 1


def test_library_has_no_pdf_link_without_the_file(assistant, monkeypatch, tmp_path):
    monkeypatch.setenv("TEXTBOOKS_DIR", str(tmp_path))
    client = TestClient(create_app(assistant))
    assert client.get("/api/library").json()["grades"][0]["units"][0]["pdf"] is None


def test_only_a_teacher_can_ask_for_a_new_summary(assistant, model, monkeypatch):
    monkeypatch.setenv("TEACHER_PIN", "4321")
    client = TestClient(create_app(assistant, status=lambda: None))
    model.json_replies = summary_replies() + summary_replies()
    assert client.get("/api/units/g7-math:u1/summary").status_code == 200            # students can read it
    assert client.get("/api/units/g7-math:u1/summary?refresh=true").status_code == 401
    assert client.get("/api/units/g7-math:u1/summary?refresh=true", headers={"X-Teacher-Pin": "4321"}).status_code == 200


def test_ask_accepts_chat_history(client, model):
    history = [{"question": "What is a proper subset?", "answer": "A subset that is not equal to the set."}]
    events = ndjson(client.post("/api/ask", json={"unit_id": "g7-math:u1", "question": "Why?", "history": history}))
    assert events[-1] == {"type": "done", "answered": True}
    assert [m["role"] for m in model.last_messages] == ["system", "user", "assistant", "user"]
