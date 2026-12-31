"""The director's weekly highlights: this week against last week."""

from datetime import datetime, timedelta

import pytest

from studyassistant.domain.errors import PermissionDenied

from .test_api import admin_token, auth, client  # noqa: F401 (fixtures)
from .test_awards import practise
from .test_learning import school, svc  # noqa: F401 (fixtures)


def test_highlights_compare_this_week_with_last(svc, school, engine, clock):  # noqa: F811
    a, b, sara = school["7A"], school["7B"], school["sara"]
    now = datetime.fromtimestamp(clock.now())
    for _ in range(5):
        practise(engine, now, a.id, None)                                   # 4/5 on unit 1
    practise(engine, now, a.id, sara.id, right=10)                          # Sara earns two badges
    for n in range(6):                                                      # unit 2: wrong every time
        engine.execute("""INSERT INTO exercise_attempts (checked_at, unit_id, class_section_id, student_id, correct, exercise_key)
                          VALUES (?, 'g7:u2', ?, NULL, 0, ?)""", (clock.now(), b.id, f"b-{n}"))
    practise(engine, now - timedelta(weeks=1), a.id, None)
    engine.execute("INSERT INTO audit_log (at, action, target_type, target_id, details_json) VALUES (?, ?, '', '', ?)",
                   (clock.now(), "live_quiz.finished", '{"players": 23}'))
    engine.execute("INSERT INTO audit_log (at, action, target_type, target_id, details_json) VALUES (?, ?, '', '', ?)",
                   (clock.now() - 8 * 86400, "live_quiz.finished", '{"players": 9}'))   # last week: not counted

    h = svc.highlights.this_week(school["admin"])
    assert h.starts <= clock.now() < h.starts + 7 * 86400
    assert (h.this_week.quizzes, h.last_week.quizzes) == (6, 1)
    assert h.this_week.exercises == 16 and h.this_week.active_students == 1
    assert (h.live_quizzes, h.live_players) == (1, 23)
    assert h.hardest[0].id == "g7:u2" and h.hardest[1].score == 0
    rows = {c.section.id: c for c in h.classes}
    assert rows[a.id].this_week.quizzes == 6 and rows[a.id].streak.this_week and rows[a.id].badges == 2
    assert rows[b.id].badges == 0 and rows[b.id].this_week.exercises == 6
    with pytest.raises(PermissionDenied):
        svc.highlights.this_week(school["teacher"])


def test_highlights_over_http(client, admin_token):  # noqa: F811
    h = client.get("/api/school/highlights", headers=auth(admin_token)).json()
    assert h["this_week"]["quizzes"] == 0 and h["classes"] == [] and h["hardest"] is None
    assert h["starts"]["ec"]
    assert client.get("/api/school/highlights").status_code == 401
