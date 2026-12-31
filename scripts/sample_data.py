"""Fill a fresh Study Assistant with a sample school, for trying the school features.

Everything goes through the HTTP API, exactly as the admin page does it, so the
same rules and checks apply. Run it against an app whose school is not set up
yet; setup needs the one-time code the server printed (read from SETUP_CODE, or
from setup-code.txt next to the database or the sign-in file):

    scripts/demo.sh                     # starts a separate demo copy on port 8001
    python scripts/sample_data.py http://localhost:8001 data/demo/demo-logins.txt

The sign-in details (staff passwords, student IDs and passwords) are written to
the file given as the second argument. With the database file as a third argument, a
few earlier weeks of practice are added too, so streaks and badges have
something to show (demo only: it writes to the file directly).
"""

from __future__ import annotations

import json
import os
import random
import sqlite3
import sys
import time
import urllib.error
import urllib.request
from datetime import date, timedelta
from pathlib import Path

PASSWORD = "demo-pass1"
STUDENT_PASSWORD = "maths-2019"   # for the students the script signs in (they had to choose their own)

STAFF = [
    # full name, username, roles, classes they teach
    ("Dawit Bekele", "dawit", ["teacher", "homeroom"], ["8A", "8B"]),
    ("Hana Girma", "hana", ["teacher", "homeroom"], ["7A", "7B"]),
    ("Meron Assefa", "meron", ["academic_lead"], []),
    ("Yared Lemma", "yared", ["lab_coordinator"], []),
]
HOMEROOM = {"7A": "hana", "7B": "hana", "8A": "dawit", "8B": "dawit"}

NAMES = [
    ("አበበ ከበደ", "M"), ("Sara Ali", "F"), ("Meron Haile", "F"), ("Yonas Tadesse", "M"), ("ሕይወት ታደሰ", "F"),
    ("Kidus Alemayehu", "M"), ("Bethlehem Getachew", "F"), ("Nahom Worku", "M"), ("ሰላም ተስፋዬ", "F"),
    ("Abel Mengistu", "M"), ("Rahel Desta", "F"), ("Eyob Kebede", "M"), ("Tsion Abebe", "F"),
    ("Biruk Tesfaye", "M"), ("Lidya Solomon", "F"), ("Natnael Girma", "M"), ("Hanna Yohannes", "F"),
    ("Samuel Bekele", "M"), ("Mahlet Asfaw", "F"), ("Dagim Fikre", "M"),
]
# Grade 8, Unit 1 (squares, square roots, cubes): question, options with the right one first, why, lesson number
QUESTIONS = [
    ("What is the square of 12?", ["144", "24", "122", "124"], "12 × 12 = 144.", 0),
    ("Which number is a perfect square?", ["49", "48", "50", "47"], "7 × 7 = 49.", 0),
    ("What is the value of (−5)²?", ["25", "−25", "10", "−10"], "(−5) × (−5) = 25.", 0),
    ("What is the positive square root of 81?", ["9", "8", "40.5", "18"], "9 × 9 = 81.", 1),
    ("What is the cube of 4?", ["64", "12", "16", "81"], "4 × 4 × 4 = 64.", 2),
    ("What is the cube root of 27?", ["3", "9", "13.5", "81"], "3 × 3 × 3 = 27.", 2),
]
# Grade 7, Unit 1 (sets), so quiz work can be set there too
QUESTIONS_7 = [
    ("How many elements does the set {2, 4, 6, 8} have?", ["4", "3", "8", "20"], "Count them: 2, 4, 6 and 8.", 0),
    ("Which of these sets is empty?", ["The whole numbers between 3 and 4", "{0}", "The even numbers less than 10", "The vowels of English"],
     "No whole number lies between 3 and 4.", 0),
    ("Which set is a proper subset of {a, b, c}?", ["{a, b}", "{a, b, c}", "{a, d}", "{c, d}"], "Every element of {a, b} is in the set, and c is left over.", 1),
    ("If A = {1, 2, 3} and B = {3, 4}, what is A ∩ B?", ["{3}", "{1, 2, 3, 4}", "{1, 2}", "{4}"], "Only 3 is in both.", 2),
    ("If A = {1, 2, 3} and B = {3, 4}, what is A ∪ B?", ["{1, 2, 3, 4}", "{3}", "{1, 2, 3}", "{3, 4}"], "All elements of A or B, each once.", 2),
]
# Grade 8 textbook, Exercise 1A ("Find the square"), with a teacher's answer key
SQUARES = [("b)", "12", "144"), ("c)", "19", "361"), ("d)", "51", "2601"), ("e)", "63", "3969"), ("f)", "100", "10000")]
QUIZ_RIGHT = [6, 5, 5, 4, 3, 2]  # each of the first 8A students knows this many of the questions above
PLAN = [("Classwork", 10, 10), ("Quizzes", 15, 15), ("Mid-semester test", 25, 25), ("Final exam", 50, 50)]
MARKS = {"Classwork": [9, 8, 7.5, 6, 8, 5, 9, 7, 6.5, 8], "Mid-semester test": [22, 19, 20, 14, 17, 11, 23, 16]}
PARENTS = ["Kebede Alemu", "Ali Mohammed", "Haile Gebre", "Tadesse Mulu", "Tesfaye Bekele"]


class Api:
    def __init__(self, base: str) -> None:
        self.base = base.rstrip("/")
        self.token = ""
        self.student_token = ""
        self.setup_code = ""
        self.changed: set[str] = set()   # students who chose their own password (STUDENT_PASSWORD)

    def call(self, method: str, path: str, body=None, *, raw: bytes | None = None):
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        req = urllib.request.Request(self.base + path, data=data, method=method)
        req.add_header("Content-Type", "text/csv" if raw is not None else "application/json")
        if self.token:
            req.add_header("Authorization", f"Bearer {self.token}")
        if self.student_token:
            req.add_header("X-Student-Token", self.student_token)
        if path == "/api/setup":
            req.add_header("X-Setup-Code", self.setup_code)
        try:
            with urllib.request.urlopen(req, timeout=60) as res:
                text = res.read().decode()
                return json.loads(text) if text else None
        except urllib.error.HTTPError as err:
            raise SystemExit(f"{method} {path} failed ({err.code}): {err.read().decode()}") from None

    def login(self, username: str, password: str) -> dict:
        self.token = ""
        res = self.call("POST", "/api/auth/login", {"username": username, "password": password})
        self.token = res["token"]
        return res["staff"]

    def student(self, card: dict) -> None:
        """Sign a student in with their card; the first time they choose their own password."""
        if card["login_id"] in self.changed:
            self.student_token = self.call("POST", "/api/login", {"username": card["login_id"], "password": STUDENT_PASSWORD})["token"]
            return
        self.student_token = self.call("POST", "/api/login", {"username": card["login_id"], "password": card["password"]})["token"]
        self.call("POST", "/api/student/password", {"current_password": card["password"], "new_password": STUDENT_PASSWORD})
        self.changed.add(card["login_id"])


def staff_logins(base: str) -> str:
    """The staff half of the sign-in file: teachers first, then everyone else."""
    def row(username: str, name: str, note: str) -> str:
        return f"  {username:<10} {PASSWORD:<12} {name:<16} {note}\n"

    teachers = [row(user, name, "teaches " + ", ".join(teaches)) for name, user, _, teaches in STAFF if teaches]
    others = [row("director", "Almaz Tesfaye", "administrator")] + [
        row(user, name, ", ".join(roles).replace("_", " ")) for name, user, roles, teaches in STAFF if not teaches]
    head = f"  {'Username':<10} {'Password':<12} {'Name':<16} "
    return (
        f"Sample school sign-in details ({base})\n"
        "Demo only: made-up people. Do not use these passwords in a real school.\n\n"
        f"TEACHERS\n  Classes, work and marks: {base}/admin\n  Answer keys:             {base}/#teacher\n\n"
        f"{head}Classes\n{''.join(teachers)}\n"
        f"OTHER STAFF\n  Sign in at {base}/admin\n\n"
        f"{head}Role\n{''.join(others)}"
    )


def setup_code(*places: str) -> str:
    """The one-time setup code: from SETUP_CODE, or the setup-code.txt the server wrote."""
    if os.getenv("SETUP_CODE"):
        return os.environ["SETUP_CODE"]
    for place in places:
        path = Path(place).parent / "setup-code.txt"
        if path.is_file():
            return path.read_text(encoding="utf-8").strip()
    raise SystemExit("No setup code: set SETUP_CODE (the server prints it when it starts).")


def main(base: str, logins_file: str, code: str) -> None:
    api = Api(base)
    if api.call("GET", "/api/setup/status")["configured"]:
        raise SystemExit("This app's school is already set up. Use a fresh database (scripts/demo.sh --reset).")

    print("School and administrator…")
    api.setup_code = code
    api.token = api.call("POST", "/api/setup", {
        "school": {"name_en": "Bole Primary School (demo)", "name_am": "ቦሌ የመጀመሪያ ደረጃ ትምህርት ቤት",
                   "school_type": "government", "region": "Addis Ababa", "zone": "Bole", "woreda": "03"},
        "admin": {"full_name": "Almaz Tesfaye", "username": "director", "password": PASSWORD},
    })["token"]

    print("Academic year 2019 E.C., subject, staff, classes…")
    year = api.call("POST", "/api/school/years", {
        "ec_year": 2019, "starts_on": "2019-01-01", "ends_on": "2019-10-30", "make_current": True})
    maths = api.call("POST", "/api/school/subjects", {"code": "MATH", "name_en": "Mathematics", "name_am": "ሒሳብ"})
    staff_ids = {}
    for name, username, roles, _ in STAFF:
        staff_ids[username] = api.call("POST", "/api/school/staff", {
            "full_name": name, "username": username, "password": "temporary1", "roles": roles})["id"]
    classes = {}
    for label, teacher in HOMEROOM.items():
        classes[label] = api.call("POST", "/api/school/classes", {
            "academic_year_id": year["id"], "grade": label[0], "name": label[1],
            "homeroom_staff_id": staff_ids[teacher]})
    for _, username, _, teaches in STAFF:
        for label in teaches:
            api.call("POST", "/api/school/teaching", {
                "staff_id": staff_ids[username], "class_section_id": classes[label]["id"], "subject_id": maths["id"]})

    print("Class lists (one CSV for the whole school)…")
    lines = ["roster_no,full_name,sex,class,guardian_name,guardian_phone"]
    for c, label in enumerate(classes):
        for n in range(10):
            name, sex = NAMES[(n + c * 5) % len(NAMES)]
            parent = PARENTS[(n + c) % len(PARENTS)]
            lines.append(f"{n + 1},{name},{sex},{label},{parent},09{11 + c}{n:02d}{c}{n}45")
    report = api.call("POST", "/api/school/students/import?commit=true", raw="\n".join(lines).encode("utf-8"))
    print(f"  {report['created']} students")

    print("Student sign-in (guardians' consent confirmed for the demo) and sign-in cards…")
    api.call("PATCH", "/api/school", {"student_mode": "signed_in", "guardian_consent_confirmed": True})
    cards = {label: api.call("POST", f"/api/school/classes/{c['id']}/cards")["cards"] for label, c in classes.items()}

    print("Checked quiz questions for unit 1 of both grades…")
    # The AI also writes questions by itself when nobody uses the app; not in the middle of a demo.
    api.call("PUT", "/api/school/question-bank/write-ahead", {"on": False})
    first_unit = {label: api.call("GET", f"/api/school/classes/{classes[label]['id']}/units")["units"][0] for label in ("7A", "8A")}
    unit8 = first_unit["8A"]
    for unit, questions in ((first_unit["7A"], QUESTIONS_7), (unit8, QUESTIONS)):
        for text, options, why, n in questions:
            added = api.call("POST", f"/api/school/question-bank/units/{unit['id']}/questions", {
                "question": text, "options": options, "answer_index": 0, "explanation": why,
                "section_id": unit["sections"][n]["id"]})
            api.call("POST", f"/api/school/question-bank/questions/{added['id']}/review", {"approve": True})

    print("Units and work for each class…")
    work = {}
    for label, c in classes.items():
        units = api.call("GET", f"/api/school/classes/{c['id']}/units")["units"]
        if not units:
            continue
        if label == "7B":  # 7B has not reached the last unit yet
            api.call("PUT", f"/api/school/classes/{c['id']}/units/{units[-1]['id']}", {"hidden": True})
        first = units[0]
        work[label] = [
            api.call("POST", f"/api/school/classes/{c['id']}/assignments", {
                "kind": "section", "unit_id": first["id"], "section_id": first["sections"][0]["id"],
                "note": "Read it and try the exercises at the end.", "due_on": "2019-04-20"}),
            api.call("POST", f"/api/school/classes/{c['id']}/assignments", {
                "kind": "section", "unit_id": first["id"], "section_id": first["sections"][1]["id"],
                "due_on": "2019-04-27"}),
            api.call("POST", f"/api/school/classes/{c['id']}/assignments", {
                "kind": "quiz", "unit_id": first["id"], "note": "Try it more than once; your best score counts."}),
        ]

    print("Chosen exercises for 8A, with the teacher's answers…")
    for _, question, answer in SQUARES:
        api.call("PUT", "/api/teacher/answer-keys", {"unit_id": unit8["id"], "question": question, "answer": answer})
    api.call("POST", f"/api/school/classes/{classes['8A']['id']}/assignments", {
        "kind": "exercises", "unit_id": unit8["id"], "section_id": unit8["sections"][0]["id"], "due_on": "2019-04-24",
        "exercises": [{"question": q, "label": label, "group": "Exercise 1A", "type": "open", "page": 7,
                       "context": "Find the square of each of the following."} for label, q, _ in SQUARES]})

    print("Assessment plans for semester 1…")
    term = year["terms"][0]["id"]
    for grade in ("7", "8"):
        plan = api.call("PUT", "/api/school/gradebook/plan", {
            "subject_id": maths["id"], "grade": grade, "term_id": term,
            "components": [{"name": n, "weight": w, "max_mark": m} for n, w, m in PLAN]})["components"]

    print("Some students have already done their reading…")
    api.token = ""
    for label, class_cards in cards.items():
        reading = [w for w in work.get(label, []) if w["kind"] == "section"]
        for i, card in enumerate(class_cards[:6]):
            api.student(card)
            for w in reading[: 2 if i < 3 else 1]:
                api.call("POST", f"/api/student/sections/{w['section']['id']}/done")
            api.call("POST", "/api/student/logout")
            api.student_token = ""

    print("Six students of 8A took the quiz…")
    quiz_work = next(w for w in work["8A"] if w["kind"] == "quiz")
    right = {text: options[0] for text, options, _, _ in QUESTIONS}
    for card, score in zip(cards["8A"], QUIZ_RIGHT):
        api.student(card)
        quiz = api.call("POST", "/api/quizzes", {"unit_id": unit8["id"]})
        answers = []
        for q in quiz["questions"]:
            key = q["options"].index(right[q["question"]])
            knows = [text for text, *_ in QUESTIONS].index(q["question"]) < score  # the later lessons are harder
            answers.append(key if knows else (key + 1) % 4)
        api.call("POST", f"/api/quizzes/{quiz['quiz_id']}/submit", {"answers": answers, "assignment_id": quiz_work["id"]})
        api.call("POST", "/api/student/logout")
        api.student_token = ""

    print("Staff choose their own passwords…")
    for _, username, _, _ in STAFF:
        api.login(username, "temporary1")
        api.call("POST", "/api/auth/password", {"current_password": "temporary1", "new_password": PASSWORD})

    print("Marks for 8A so far…")
    api.login("dawit", PASSWORD)
    sheet = f"/api/school/classes/{classes['8A']['id']}/marks/{maths['id']}/{term}"
    part = {c["name"]: c["id"] for c in plan}
    api.call("PUT", sheet + "/quizzes", {"component_id": part["Quizzes"], "assignment_ids": [quiz_work["id"]]})
    api.call("PUT", sheet, {"marks": [
        {"student_id": card["student_id"], "component_id": part[name], "value": str(mark)}
        for name, marks in MARKS.items() for card, mark in zip(cards["8A"], marks)]})
    api.token = ""

    with open(logins_file, "w", encoding="utf-8") as out:
        out.write(staff_logins(base))
        out.write(f"\nSTUDENTS\n  Sign in at {base} with the student ID and password.\n"
                  "  'card' passwords are the temporary ones printed on the card: the first sign-in asks the\n"
                  "  student to choose their own. The others have already chosen theirs.\n")
        for label, class_cards in cards.items():
            out.write(f"\n  {label}\n")
            for card in class_cards:
                chosen = card["login_id"] in api.changed
                password = STUDENT_PASSWORD if chosen else f"{card['password']:<10} (card)"
                out.write(f"    {card['roster_no']:>2}. {card['full_name']:<22} ID {card['login_id']}  password {password}\n")
    print(f"Done. Sign-in details: {logins_file}")


# Earlier weeks of practice per class: 8A has the longest streak, 7B none.
HISTORY_WEEKS = {"8A": 5, "7A": 3, "8B": 1}


def add_history(db_path: str, weeks: dict[str, int] = HISTORY_WEEKS) -> None:
    """Six students per class check three textbook exercises a week; two of them aced a quiz."""
    rng, now, week = random.Random(7), time.time(), 7 * 86400
    con = sqlite3.connect(db_path)
    with con:
        classes = {f"{g}{n}": cid for cid, g, n in con.execute("SELECT id, grade, name FROM class_sections")}
        for label, count in weeks.items():
            cid, unit = classes[label], f"g{label[0]}-math:u1"
            students = [r[0] for r in con.execute(
                "SELECT student_id FROM enrollments WHERE class_section_id = ? AND status = 'active' ORDER BY roster_no", (cid,))]
            section = f"{unit}:s1.1"
            quiz = con.execute("SELECT id FROM quizzes WHERE unit_id = ? LIMIT 1", (unit,)).fetchone()
            if quiz is None:
                con.execute("INSERT INTO quizzes (id, created_at, unit_id, language, questions_json) VALUES (?, ?, ?, 'en', '[]')",
                            (f"history-{unit}", now - count * week, unit))
                quiz = (f"history-{unit}",)
            for w in range(1, count + 1):
                for i, sid in enumerate(students[:6]):
                    for k in range(3):
                        con.execute(
                            """INSERT INTO exercise_attempts (checked_at, unit_id, section_id, class_section_id, student_id, correct, exercise_key)
                               VALUES (?, ?, ?, ?, ?, ?, ?)""",
                            (now - w * week + 60 * i + k, unit, section, cid, sid, int(rng.random() < .8), f"history-{sid}-{w}-{k}"))
            for sid in students[:2]:
                con.execute("""INSERT INTO quiz_attempts (quiz_id, submitted_at, score, total, class_section_id, student_id)
                               VALUES (?, ?, 5, 5, ?, ?)""", (quiz[0], now - min(3, count) * week, cid, sid))
    con.close()
    print("Earlier weeks of practice added (streaks and badges)")


def add_attendance(db_path: str, days: int = 20) -> None:
    """The last four weeks of registers. Most students come every day; in each class one
    misses about one day in five (chronic) and one about one in ten (close to chronic)."""
    rng, today = random.Random(11), date.today()
    con = sqlite3.connect(db_path)
    with con:
        start = con.execute("SELECT starts_on FROM academic_years WHERE is_current = 1").fetchone()
        first = date.fromisoformat(start[0]) if start else today - timedelta(days=60)
        school_days, d = [], today - timedelta(days=1)
        while len(school_days) < days and d >= first:
            if d.weekday() < 5:
                school_days.append(d)
            d -= timedelta(days=1)
        for (cid,) in con.execute("SELECT id FROM class_sections").fetchall():
            students = [r[0] for r in con.execute(
                "SELECT student_id FROM enrollments WHERE class_section_id = ? AND status = 'active' ORDER BY roster_no", (cid,))]
            for day in school_days:
                for i, sid in enumerate(students):
                    away = {len(students) - 1: .22, len(students) - 2: .12}.get(i, .02)
                    roll = rng.random()
                    mark = "absent" if roll < away else "late" if roll > .97 else "present"
                    if mark == "absent" and rng.random() < .3:
                        mark = "excused"
                    con.execute("""INSERT OR IGNORE INTO attendance (class_section_id, student_id, day, status, note, recorded_at)
                                   VALUES (?, ?, ?, ?, ?, ?)""",
                                (cid, sid, day.isoformat(), mark, "sick" if mark == "excused" else "", time.time()))
    con.close()
    print(f"Attendance registers added for {len(school_days)} school days")


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2], setup_code(*sys.argv[2:]))
    if len(sys.argv) == 4:
        add_history(sys.argv[3])
        add_attendance(sys.argv[3])
