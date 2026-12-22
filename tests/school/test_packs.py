"""Sharing packs: nothing personal leaves, nothing unchecked comes in, and nothing is approved by itself."""

import json
from dataclasses import replace

import pytest

from studyassistant.api.routers.packs import uploaded_pack
from studyassistant.application.school.academic import ec_date
from studyassistant.application.school.lesson_plans import PlanEdit, PlanInput
from studyassistant.application.school.packs import PackChoice, PackRequest
from studyassistant.application.school.question_bank import QuestionInput
from studyassistant.application.school.setup import FirstAdmin, SchoolProfile
from studyassistant.container import build_school_services
from studyassistant.domain.errors import NotFound, PermissionDenied, ValidationFailed
from studyassistant.domain.school import packs as rules
from studyassistant.domain.school.entities import SchoolType
from studyassistant.domain.school.learning import CatalogSection, CatalogUnit
from studyassistant.domain.school.lesson_plans import Step
from studyassistant.domain.school.question_bank import QuestionStatus
from studyassistant.infrastructure.curriculum_catalog import StaticCatalog
from studyassistant.infrastructure.db.engine import SQLiteEngine

from .conftest import PlainHasher
from .test_api import admin_token, auth, client  # noqa: F401 (fixtures)
from .test_learning import INTEGERS, SETS, SQUARES, school, svc  # noqa: F401 (fixtures)

S1 = "g7:u1:s1.1"


def add_question(svc, staff, text, unit_id="g7:u1", approve_by=None, section_id=S1):
    q = svc.question_bank.add(staff, unit_id, QuestionInput(text, ["4", "5", "6", "7"], 0, "Add them.", section_id))
    if approve_by:
        svc.question_bank.review(approve_by, q.id, True)
    return q


def add_plan(svc, teacher, class_id):
    plan = svc.lesson_plans.create(teacher, class_id, PlanInput(S1, 40, ec_date("2019-03-05"), use_ai=False))
    return svc.lesson_plans.update(teacher, plan.id, PlanEdit(
        "Meeting sets", 40, ec_date("2019-03-05"), ["Define a set"], ["Chalkboard"],
        [Step("introduction", 5, "Ask", "Answer"), Step("presentation", 20, "Explain", "Listen"),
         Step("stabilization", 10, "Help", "Practise"), Step("evaluation", 5, "Check", "Show")],
        ["What is a set?"], "Exercise 1.1", "Abebe and Sara did not follow"))


@pytest.fixture
def stock(svc, school):
    """Two approved questions, one waiting, and a finished lesson plan."""
    admin, teacher = school["admin"], school["teacher"]
    return {"approved": [add_question(svc, teacher, f"What is {n} + {n}?", approve_by=admin) for n in (2, 3)],
            "waiting": add_question(svc, teacher, "Is this one approved?"),
            "plan": add_plan(svc, teacher, school["7A"].id)}


def make(svc, school, stock, **changes) -> bytes:
    request = PackRequest(**{"name": "Sets, term 1", "units": {"g7:u1": None}, "plan_ids": [stock["plan"].id], **changes})
    return svc.packs.make(school["teacher"], request)[1]


@pytest.fixture
def other(clock):
    """Another school with the same textbooks, and its people."""
    s = build_school_services(SQLiteEngine(":memory:"), StaticCatalog([SETS, INTEGERS, SQUARES]), clock=clock, hasher=PlainHasher())
    _, admin = s.setup.run(SchoolProfile("Kality School", SchoolType.GOVERNMENT), FirstAdmin("Lensa Admin", "lensa", "admin-pass1"))
    year = s.academic.create_year(admin, 2019, ec_date("2019-01-01"), ec_date("2019-10-30"))
    teacher = s.staff.create(admin, "Tigist Haile", "tigist", "temporary1", ["teacher"])
    maths = s.academic.create_subject(admin, "MATH", "Mathematics")
    classes = {g + n: s.academic.create_class(admin, year.id, g, n) for g, n in (("7", "A"), ("7", "B"), ("7", "C"), ("8", "A"))}
    for label in ("7A", "7B", "8A"):
        s.staff.assign(admin, teacher.id, classes[label].id, maths.id)
    return {"svc": s, "admin": admin, "teacher": teacher, **classes}


# ------------------------------------------------------------------- making


def test_a_pack_holds_only_the_teaching_content(svc, school, stock):
    raw = make(svc, school, stock)
    data = json.loads(raw)
    assert set(data) == {"format", "version", "checksum", "content"}
    content = data["content"]
    assert set(content) == {"name", "note", "author", "school", "units", "questions", "plans"}
    assert content["author"] == content["school"] == ""
    assert set(content["questions"][0]) == {"unit_id", "section_id", "question", "options", "answer_index", "explanation", "page"}
    assert set(content["plans"][0]) == {"unit_id", "section_id", "title", "period_minutes", "objectives", "materials",
                                        "steps", "assessment", "homework", "written_by_ai"}
    assert [q["question"] for q in content["questions"]] == ["What is 2 + 2?", "What is 3 + 3?"]       # approved only
    private = ["Dawit", "dawit", "Almaz", "almaz", "Bole", "Abebe", "Sara", "2026", "2019", school["teacher"].id,
               school["admin"].id, school["7A"].id, stock["plan"].id, *(q.id for q in stock["approved"])]
    assert not [p for p in private if p in raw.decode()]


def test_names_travel_only_when_asked_for(svc, school, stock):
    content = json.loads(make(svc, school, stock, show_author=True))["content"]
    assert (content["author"], content["school"]) == ("Dawit Bekele", "")
    content = json.loads(make(svc, school, stock, show_school=True))["content"]
    assert (content["author"], content["school"]) == ("", "Bole Primary School")


def test_single_questions_can_be_chosen_but_only_approved_ones(svc, school, stock):
    one = stock["approved"][1].id
    content = json.loads(make(svc, school, stock, units={"g7:u1": [one]}, plan_ids=[]))["content"]
    assert [q["question"] for q in content["questions"]] == ["What is 3 + 3?"]
    with pytest.raises(ValidationFailed, match="no longer approved"):
        make(svc, school, stock, units={"g7:u1": [stock["waiting"].id]})
    with pytest.raises(NotFound):
        make(svc, school, stock, units={"g9:u9": None})
    with pytest.raises(ValidationFailed, match="at least one"):
        make(svc, school, stock, units={}, plan_ids=[])


def test_only_the_author_shares_a_lesson_plan_and_only_teachers_make_packs(svc, school, stock):
    with pytest.raises(ValidationFailed, match="that you wrote"):
        svc.packs.make(school["admin"], PackRequest("Not mine", plan_ids=[stock["plan"].id]))
    coordinator = svc.staff.create(school["admin"], "Yared Tadesse", "yared", "temporary1", ["lab_coordinator"])
    pack = uploaded_pack(make(svc, school, stock))
    for refused in (lambda: svc.packs.make(coordinator, PackRequest("Sets", units={"g7:u1": None})),
                    lambda: svc.packs.preview(coordinator, pack),
                    lambda: svc.packs.import_(coordinator, pack, PackChoice(["g7:u1"], [], []))):
        with pytest.raises(PermissionDenied):
            refused()


def test_file_names_are_safe():
    assert rules.file_name('../../etc/pass"wd\r\n: x') == "etc-pass-wd-x.studypack"
    assert rules.file_name("የ7ኛ ክፍል ስብስቦች") == "የ7ኛ-ክፍል-ስብስቦች.studypack"
    assert rules.file_name("...") == "pack.studypack"
    assert len(rules.file_name("a" * 80)) < 75


# ------------------------------------------------------------------ opening


def test_another_school_looks_inside_then_imports(svc, school, stock, other):
    pack, there, teacher = uploaded_pack(make(svc, school, stock)), other["svc"], other["teacher"]
    add_question(there, teacher, "what is 2 + 2")                         # they have one of the two already
    preview = there.packs.preview(teacher, pack)
    unit = preview.units[0]
    assert (unit.new, unit.already_here, unit.unusable) == (1, 1, 0)
    assert [q.question for q in unit.samples] == ["What is 3 + 3?"]
    assert preview.plans[0].usable and not preview.plans[0].already_mine and not preview.different_titles
    assert there.lesson_plans.list(teacher) == [] and len(there.question_bank.questions(teacher, "g7:u1")[1]) == 1

    choice = PackChoice(["g7:u1"], [0], [other["7B"].id])
    report = there.packs.import_(teacher, pack, choice)
    assert (report.questions, report.plans, report.duplicates, report.unusable) == (1, 1, 1, 0)
    question = there.question_bank.questions(teacher, "g7:u1")[1][-1]
    assert question.status == QuestionStatus.DRAFT and question.source["pack"] == "Sets, term 1"
    plan = there.lesson_plans.list(teacher)[0]
    assert (plan.created_by, plan.class_section_id, plan.title) == (teacher.id, other["7B"].id, "Meeting sets")
    assert plan.notes == "" and plan.lesson_on is None and plan.steps == stock["plan"].steps

    again = there.packs.import_(teacher, pack, choice)
    assert (again.questions, again.plans, again.duplicates) == (0, 0, 3)
    assert there.packs.preview(teacher, pack).plans[0].already_mine


def test_even_a_reviewer_does_not_approve_by_importing(svc, school, stock, other):
    other["svc"].packs.import_(other["admin"], uploaded_pack(make(svc, school, stock)), PackChoice(["g7:u1"], [], []))
    assert other["svc"].question_bank.approved_count("g7:u1") == 0


def test_plans_go_to_the_teachers_own_class_of_the_right_grade(svc, school, stock, other):
    pack, there = uploaded_pack(make(svc, school, stock)), other["svc"]

    def import_to(*labels):
        return there.packs.import_(other["teacher"], pack, PackChoice(["g7:u1"], [0], [other[x].id for x in labels]))

    with pytest.raises(PermissionDenied):
        import_to("7C")
    with pytest.raises(ValidationFailed, match="Grade 7 class"):
        import_to("8A")
    with pytest.raises(ValidationFailed, match="one class for each grade"):
        import_to("7A", "7B")
    assert there.question_bank.questions(other["teacher"], "g7:u1")[1] == []      # refused: nothing at all was added
    for choice in (PackChoice(["g7:u2"], [], []), PackChoice([], [5], []), PackChoice([], [-1], []), PackChoice([], [], [])):
        with pytest.raises(ValidationFailed):
            there.packs.import_(other["teacher"], pack, choice)


def test_import_is_all_or_nothing(svc, school, stock, other, monkeypatch):
    there = other["svc"]

    def broken(plan):
        raise RuntimeError("disk full")

    monkeypatch.setattr(there.packs.ctx.lesson_plans, "save", broken)
    with pytest.raises(RuntimeError):
        there.packs.import_(other["teacher"], uploaded_pack(make(svc, school, stock)), PackChoice(["g7:u1"], [0], [other["7A"].id]))
    assert there.question_bank.questions(other["teacher"], "g7:u1")[1] == []


def test_unknown_units_and_other_titles_are_reported(svc, school, stock, clock):
    renamed = CatalogUnit("g7:u1", "7", 1, "Groups of things", (CatalogSection("g7:u1:s1.2", "1.2", "Relations"),))
    there = build_school_services(SQLiteEngine(":memory:"), StaticCatalog([renamed]), clock=clock, hasher=PlainHasher())
    _, admin = there.setup.run(SchoolProfile("Kality School", SchoolType.GOVERNMENT), FirstAdmin("Lensa Admin", "lensa", "admin-pass1"))
    add_question(svc, school["teacher"], "What is -1 + 5?", "g7:u2", approve_by=school["admin"], section_id=None)
    pack = uploaded_pack(make(svc, school, stock, units={"g7:u1": None, "g7:u2": None}))
    preview = there.packs.preview(admin, pack)
    assert preview.unknown_units == [("Grade 7, Unit 2: Integers", 1)]
    assert [(a.title, b.title) for a, b in preview.different_titles] == [("Groups of things", "Sets")]
    assert preview.plans[0].unit is None and not preview.plans[0].usable          # section 1.1 is not in this book
    report = there.packs.import_(admin, pack, PackChoice(["g7:u1", "g7:u2"], [], []))
    assert (report.questions, report.unusable) == (2, 1)
    assert {q.section_id for q in there.question_bank.questions(admin, "g7:u1")[1]} == {None}


# ---------------------------------------------------------- untrusted files


def edited(raw: bytes, change, **envelope) -> bytes:
    """The pack changed by someone who also computes the checksum again."""
    data = json.loads(raw)
    change(data["content"])
    return json.dumps({**data, "checksum": rules._checksum(data["content"]), **envelope}).encode()


def test_damaged_foreign_and_newer_files_are_explained(svc, school, stock):
    raw = make(svc, school, stock)
    assert uploaded_pack(b"\xef\xbb\xbf" + raw).name == "Sets, term 1"
    for bad, message in [
        (raw[:-300], "damaged"), (raw.replace(b"3 + 3", b"3 + 8"), "damaged"),
        (edited(raw, lambda c: None, version="1"), "damaged"), (edited(raw, lambda c: None, version=True, checksum="x"), "damaged"),
        (edited(raw, lambda c: None, content=[]), "damaged"),
        (edited(raw, lambda c: None, version=2, content="?"), "newer version"),
        (json.dumps({"format": rules.OLD_FORMAT, "version": 1, "questions": ["?"]}).encode(), "damaged"),
        (b"", "not a sharing pack"), (b"\x89PNG\r\n\xff", "not a sharing pack"), (b"[]", "not a sharing pack"),
        (b"[" * 200_000, "not a sharing pack"), (b"1" * 5000, "not a sharing pack"), (b'{"format": []}', "not a sharing pack"),
        (b" " * (rules.MAX_BYTES + 1), "too large"),
    ]:
        with pytest.raises(ValidationFailed, match=message):
            uploaded_pack(bad)


def test_an_older_question_pack_still_opens_and_waits_for_approval(svc, school):
    old = {"format": rules.OLD_FORMAT, "version": 1, "exported_at": 1.0, "questions": [
        {"unit_id": "g7:u1", "section_id": "g7:u1:s1.1", "question": "What is 9 + 9?", "options": ["18", "19", "20", "21"],
         "answer_index": 0, "explanation": "", "checked_by": "calculator", "source": {"unit": "Sets", "page": 4}}]}
    pack = uploaded_pack(json.dumps(old).encode())
    report = svc.packs.import_(school["teacher"], pack, PackChoice(["g7:u1"], [], []))
    assert report.questions == 1
    (q,) = [q for q in svc.question_bank.questions(school["admin"], "g7:u1")[1] if q.question == "What is 9 + 9?"]
    assert q.status == "draft" and q.source["page"] == 4


@pytest.mark.parametrize("change", [
    lambda c: c.update(students=[]),
    lambda c: c.update(name=5),
    lambda c: c.update(name="\ud800 pack"),
    lambda c: c.update(note="x" * 501),
    lambda c: c.update(questions=c["questions"] * 1500),
    lambda c: c.update(plans=c["plans"] * 101),
    lambda c: c["questions"][0].update(status="approved"),
    lambda c: c["questions"][0].update(answer_index=4),
    lambda c: c["questions"][0].update(answer_index=True),
    lambda c: c["questions"][0].update(question="x" * 601),
    lambda c: c["questions"][0].update(options=["1", "2", "3"]),
    lambda c: c["plans"][0].update(created_by="someone"),
    lambda c: c["plans"][0].update(homework="x" * 2001),
    lambda c: c["plans"][0].update(period_minutes=float("inf")),
    lambda c: c["plans"][0]["steps"][0].update(minutes="5"),
])
def test_wrong_shapes_are_refused(svc, school, stock, change):
    with pytest.raises(ValidationFailed):
        uploaded_pack(edited(make(svc, school, stock), change))


def test_improper_items_are_counted_not_imported(svc, school, stock, other):
    def spoil(content):
        content["questions"][0]["options"] = ["1", "1", "2", "3"]
        content["plans"][0]["steps"][0]["stage"] = "party"

    pack, there = uploaded_pack(edited(make(svc, school, stock), spoil)), other["svc"]
    preview = there.packs.preview(other["teacher"], pack)
    assert (preview.units[0].new, preview.units[0].unusable, preview.plans[0].usable) == (1, 1, False)
    report = there.packs.import_(other["teacher"], pack, PackChoice(["g7:u1"], [0], [other["7A"].id]))
    assert (report.questions, report.plans, report.unusable) == (1, 0, 2)


def test_a_pack_too_big_to_open_is_never_made():
    question = rules.PackQuestion("g7:u1", None, "ሀ" * 600, tuple("ለ" * 199 + str(n) for n in range(4)), 0, "ሐ" * 1000)
    pack = rules.Pack("Big", questions=(question,) * 1000)
    with pytest.raises(ValidationFailed, match="too big"):
        rules.write_pack(pack)
    with pytest.raises(ValidationFailed, match="at most"):
        replace(pack, questions=(question,) * 2001)


# --------------------------------------------------------------------- HTTP


def test_packs_over_http(client, admin_token):  # noqa: F811
    headers = auth(admin_token)
    unit = client.get("/api/school/question-bank/units", headers=headers).json()["units"][0]
    base = "/api/school/question-bank"
    q = client.post(f"{base}/units/{unit['id']}/questions", headers=headers, json={
        "question": "What is 2 + 2?", "options": ["4", "5", "6", "7"], "answer_index": 0}).json()
    client.post(f"{base}/questions/{q['id']}/review", headers=headers, json={"approve": True})

    made = client.post("/api/school/packs", headers=headers, json={"name": "Ünit \"1\"", "units": [{"unit_id": unit["id"]}]})
    assert made.status_code == 200, made.text
    assert "%C3%9Cnit-1.studypack" in made.headers["content-disposition"]
    seen = client.post("/api/school/packs/preview", headers=headers, content=made.content)
    assert seen.status_code == 200, seen.text
    assert (seen.json()["units"][0]["new"], seen.json()["units"][0]["already_here"]) == (0, 1)
    taken = client.post("/api/school/packs/import", headers=headers, params={"unit_id": unit["id"]}, content=made.content)
    assert taken.json() == {"questions": 0, "plans": 0, "duplicates": 1, "unusable": 0}

    assert client.post("/api/school/packs/preview", headers=headers, content=b"x" * (rules.MAX_BYTES + 1)).status_code == 422
    for path in ("", "/preview", "/import"):
        assert client.post(f"/api/school/packs{path}", content=b"{}").status_code == 401
