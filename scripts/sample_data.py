"""Fill a fresh Study Assistant with a sample school, for trying the school features.

Everything goes through the HTTP API, exactly as the admin page does it, so the
same rules and checks apply. Run it against an app whose school is not set up
yet, on the same computer (setup only runs from the lab PC itself):

    scripts/demo.sh                     # starts a separate demo copy on port 8001
    python scripts/sample_data.py http://localhost:8001 data/demo/demo-logins.txt

The sign-in details (staff passwords, student PINs) are written to the file
given as the second argument.
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request

PASSWORD = "demo-pass1"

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
PARENTS = ["Kebede Alemu", "Ali Mohammed", "Haile Gebre", "Tadesse Mulu", "Tesfaye Bekele"]


class Api:
    def __init__(self, base: str) -> None:
        self.base = base.rstrip("/")
        self.token = ""
        self.student_token = ""

    def call(self, method: str, path: str, body=None, *, raw: bytes | None = None):
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        req = urllib.request.Request(self.base + path, data=data, method=method)
        req.add_header("Content-Type", "text/csv" if raw is not None else "application/json")
        if self.token:
            req.add_header("Authorization", f"Bearer {self.token}")
        if self.student_token:
            req.add_header("X-Student-Token", self.student_token)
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


def main(base: str, logins_file: str) -> None:
    api = Api(base)
    if api.call("GET", "/api/setup/status")["configured"]:
        raise SystemExit("This app's school is already set up. Use a fresh database (scripts/demo.sh --reset).")

    print("School and administrator…")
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

    print("PIN sign-in (guardians' consent confirmed for the demo) and cards…")
    api.call("PATCH", "/api/school", {"student_mode": "signed_in", "guardian_consent_confirmed": True})
    cards = {label: api.call("POST", f"/api/school/classes/{c['id']}/pins")["cards"] for label, c in classes.items()}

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

    print("Some students have already done their reading…")
    api.token = ""
    for label, class_cards in cards.items():
        reading = [w for w in work.get(label, []) if w["kind"] == "section"]
        for i, card in enumerate(class_cards[:6]):
            api.student_token = api.call("POST", "/api/student/login", {
                "class_id": classes[label]["id"], "student_id": card["student_id"], "pin": card["pin"]})["token"]
            for w in reading[: 2 if i < 3 else 1]:
                api.call("POST", f"/api/student/sections/{w['section']['id']}/done")
            api.call("POST", "/api/student/logout")
            api.student_token = ""

    print("Staff choose their own passwords…")
    for _, username, _, _ in STAFF:
        api.login(username, "temporary1")
        api.call("POST", "/api/auth/password", {"current_password": "temporary1", "new_password": PASSWORD})
    api.token = ""

    with open(logins_file, "w", encoding="utf-8") as out:
        out.write(f"Sample school sign-in details ({base})\n\n")
        out.write(f"Staff (all passwords: {PASSWORD}) at {base}/admin\n")
        out.write("  director  administrator (Almaz Tesfaye)\n")
        for name, username, roles, teaches in STAFF:
            out.write(f"  {username:<9} {', '.join(roles)} ({name}){'; teaches ' + ', '.join(teaches) if teaches else ''}\n")
        out.write(f"\nStudents at {base}: choose the class, then the name, then the PIN\n")
        for label, class_cards in cards.items():
            out.write(f"\n  {label}\n")
            for card in class_cards:
                out.write(f"    {card['roster_no']:>2}. {card['full_name']:<22} PIN {card['pin']}\n")
    print(f"Done. Sign-in details: {logins_file}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
