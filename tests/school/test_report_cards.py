"""Report cards: both terms, year average, rank, conduct and remarks."""

import pytest

from studyassistant.application.school.gradebook import MarkInput
from studyassistant.domain.errors import NotFound, PermissionDenied, ValidationFailed
from studyassistant.domain.school.report_cards import Remark, mean, rank

from .test_api import admin_token, auth, client  # noqa: F401 (fixtures)
from .test_gradebook import PLAN, book  # noqa: F401 (fixtures)
from .test_learning import school, svc  # noqa: F401 (fixtures)


def test_rank_shares_places_and_skips_missing():
    assert rank({"a": 80, "b": 95, "c": 80, "d": None, "e": 70}) == {"b": 1, "a": 2, "c": 2, "e": 4}
    assert mean([50, 60]) == 55 and mean([50, None]) is None and mean([]) is None
    assert Remark(" b ", "  Works   hard ") == Remark("B", "Works hard")
    with pytest.raises(ValidationFailed):
        Remark("E")
    with pytest.raises(ValidationFailed):
        Remark("", "x" * 301)


def full(svc, b, term, who, final):  # noqa: F811
    plan = {c.name: c.id for c in svc.gradebook.plan(b["admin"], b["maths"].id, "7", term.id)}
    svc.gradebook.save_marks(b["teacher"], b["7A"].id, b["maths"].id, term.id,
                             [MarkInput(b[who].id, plan[c], v) for c, v in (("Quizzes", "10"), ("Mid test", "50"), ("Final", final))])


def test_report_cards_cover_the_year(svc, book):  # noqa: F811
    admin, a = book["admin"], book["7A"]
    year = svc.academic.current_year()
    t1, t2 = sorted(year.terms, key=lambda t: t.sequence)[:2]
    svc.gradebook.set_plan(admin, book["maths"].id, "7", t2.id, PLAN)
    full(svc, book, t1, "sara", "90")      # 95
    full(svc, book, t1, "abebe", "100")    # 100
    full(svc, book, t2, "sara", "100")     # 100
    full(svc, book, t2, "abebe", "50")     # 75

    with pytest.raises(PermissionDenied):
        svc.report_cards.for_class(book["teacher"], a.id)          # subject teacher, not homeroom
    r = svc.report_cards.for_class(admin, a.id)
    assert [t.id for t in r.terms] == [t1.id, t2.id] and r.ranked == 2
    cards = {c.entry.student.full_name: c for c in r.cards}
    sara, abebe = cards["Sara"], cards["Abebe"]
    assert [t.rank for t in sara.terms] == [2, 1] and [t.rank for t in abebe.terms] == [1, 2]
    assert (sara.average, sara.rank, abebe.average, abebe.rank) == (97.5, 1, 87.5, 2)
    assert sara.subject_averages == {book["maths"].id: 97.5} and not abebe.below_pass

    svc.academic.set_homeroom(admin, a.id, book["teacher"].id)
    svc.report_cards.set_remark(book["teacher"], a.id, book["sara"].id, t1.id, "a", "Helps classmates.")
    again = {c.entry.student.full_name: c for c in svc.report_cards.for_class(book["teacher"], a.id).cards}
    assert again["Sara"].terms[0].remark == Remark("A", "Helps classmates.")
    svc.report_cards.set_remark(book["teacher"], a.id, book["sara"].id, t1.id, "", "")   # cleared
    assert svc.report_cards.for_class(admin, a.id).cards[1].terms[0].remark.empty
    with pytest.raises(NotFound):
        svc.report_cards.set_remark(admin, book["7B"].id, book["sara"].id, t1.id, "A", "")   # not in 7B


def test_report_cards_over_http(client, admin_token):  # noqa: F811
    h = auth(admin_token)
    year = client.post("/api/school/years", headers=h, json={
        "ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30", "make_current": True}).json()
    a = client.post("/api/school/classes", headers=h, json={"academic_year_id": year["id"], "grade": "7", "name": "A"}).json()
    r = client.get(f"/api/school/classes/{a['id']}/report-cards", headers=h).json()
    assert r["cards"] == [] and r["terms"] == [] and r["year"]["label"] == "2019 E.C."
    assert client.get(f"/api/school/classes/{a['id']}/report-cards").status_code == 401
    bad = client.put(f"/api/school/classes/{a['id']}/report-cards/x/{year['terms'][0]['id']}", headers=h, json={"conduct": "A"})
    assert bad.status_code == 404
