# Architecture

The Study Assistant follows a **clean (layered) architecture**. Business rules
sit in the middle and know nothing about the web framework, the database or
the AI runtime. Those are plugged in at the edges, so each can change without
rewriting the rules.

```
            ┌───────────────────────────────────────────────┐
            │  api/  ·  app.py  (FastAPI: HTTP in and out)    │
            │  container.py     (wires concrete classes)      │
            └───────────────┬───────────────────────────────┘
                            │ calls
            ┌───────────────▼───────────────────────────────┐
            │  application/   use cases + ports (interfaces) │◄──────┐
            └───────────────┬───────────────────────────────┘       │ implements
                            │ uses                                   │
            ┌───────────────▼───────────────────────────────┐  ┌────┴──────────────────────┐
            │  domain/   entities, rules, Ethiopian calendar │  │  infrastructure/           │
            │            (pure Python)                       │  │  SQLite, migrations,       │
            └────────────────────────────────────────────────┘  │  password hashing, clock   │
                                                                 └────────────────────────────┘
```

## The dependency rule

Imports point **inward only**:

| Layer | May import | Must not import |
| --- | --- | --- |
| `domain/` | the standard library | application, infrastructure, api, FastAPI, pydantic, sqlite3 |
| `application/` | domain | infrastructure, api, FastAPI, sqlite3 |
| `infrastructure/` | application (ports), domain | api, FastAPI |
| `api/`, `app.py`, `container.py` | everything | — |

`tests/test_architecture.py` enforces this on every test run.

## Folder map

```
studyassistant/
├── domain/                     Pure business rules
│   ├── errors.py               ValidationFailed, NotFound, Conflict, PermissionDenied, ...
│   ├── calendar.py             Ethiopian calendar ⇄ Gregorian (exact, via Julian Day Number)
│   └── school/
│       ├── entities.py         School, AcademicYear, Term, Subject, ClassSection, Staff, ...
│       ├── students.py         Student, Enrollment, PIN and phone rules
│       ├── learning.py         CatalogUnit (a textbook unit as the school sees it), Assignment
│       ├── question_bank.py    BankQuestion and its review states
│       ├── insights.py         Period, Tally, weakest sections, grouping similar questions
│       ├── gradebook.py        Assessment plan, marks, totals, mark-list states
│       └── roles.py            Roles and the permissions each one grants
├── application/                Use cases
│   ├── ports.py                Interfaces: repositories, clock, password hasher, tokens, audit log
│   ├── tables.py               Sheet: what a use case hands over for an export
│   └── school/
│       ├── context.py          SchoolContext (all ports in one bundle) + require(permission)
│       ├── setup.py            First-run setup: school + first admin
│       ├── auth.py             Sign-in, lock-out, sessions, password change
│       ├── academic.py         School profile, academic years and terms, subjects, classes
│       ├── staff.py            Staff accounts, roles, teaching assignments
│       ├── students.py         Roster import (preview / commit), class lists, transfers,
│       │                       PIN cards; student sign-in (StudentAuthService)
│       ├── learning.py         Units per class, assignments, progress, class activity
│       ├── question_bank.py    Drafting (background job), review, instant quizzes
│       ├── insights.py         Reports per section, student and school; live class
│       ├── gradebook.py        Plans, mark entry, app-quiz marks, submit / lock, results
│       ├── system.py           Health, backups, restore, retention, anonymous usage export
│       └── audit.py            Reading the audit log
├── infrastructure/             Adapters to the outside world
│   ├── db/engine.py            The one SQLite connection: WAL, foreign keys, transactions
│   ├── db/migrations/          Numbered SQL migrations (0001_... to 0009_...)
│   ├── school/repositories.py  SQLite implementations of the school ports
│   ├── school/activity.py, gradebook.py, system.py  The same for reports, marks and system state
│   ├── backups.py              Consistent database copies, USB sticks, restore
│   ├── jobs.py                 One background worker; the daily work timer
│   ├── xlsx.py, qr.py          Excel files and QR codes with the standard library only
│   ├── network.py              The lab PC's own addresses (for the QR cards)
│   ├── importers/roster_csv.py Class lists from Excel (CSV UTF-8, ; or , , Amharic headers)
│   ├── curriculum_catalog.py   CurriculumCatalog over the search index's units
│   └── security.py             scrypt passwords, tokens, PINs, UUIDs, system clock
├── api/                        HTTP layer
│   ├── dependencies.py         Services, current staff, permission guards, setup guard
│   ├── errors.py               Domain errors → HTTP status + one JSON error shape
│   ├── schemas.py              Request models and response shapes (Ethiopian-calendar dates)
│   └── routers/                auth.py (/api/setup, /api/auth), school.py (/api/school),
│                               students.py (roster, PIN cards, /api/student sign-in),
│                               learning.py (class units, assignments, progress, student home),
│                               question_bank.py, insights.py, gradebook.py,
│                               system.py (/api/system, exports and erasing under /api/school)
├── container.py                Composition root: picks the concrete classes
└── app.py                      FastAPI app: mounts the routers + the student/teacher routes

static/
├── textbook.js                 Textbook text → lesson blocks and exercises (both pages use it)
├── index.html, app.js          Student page (class choice, PIN sign-in, work from the teacher)
└── admin/                      School administration at /admin: ES modules, no build step
    ├── main.js                 Hash router; menu entries shown by permission
    ├── api.js, ui.js           Fetch wrapper (staff token in sessionStorage); DOM helpers
    ├── i18n.js                 Amharic labels, keyed by the English text
    └── views/                  One module per screen
```

## Who is learning

Student requests carry either `X-Student-Token` (signed in with a PIN card)
or `X-Class-Id` (class chosen, anonymous), or nothing (as before classes
existed). `api/dependencies.current_learner` turns that into a `Learner`.

- **What a class may open:** its own grade follows the class's choices
  (`class_unit_visibility`, else the school-wide `hidden_units`); other grades
  follow the school-wide setting so students can revise.
- **What is recorded:** questions, quiz attempts and checked exercises carry
  `class_section_id` and, when signed in, `student_id`. A quiz on a unit with
  quiz work counts for that assignment. Finished sections are stored per
  student (`section_progress`).
- **Per textbook section:** questions, checked exercises and each quiz answer
  (`quiz_answers`) also carry the `section_id`, so insights can name the lesson
  that is weak. Rows from before migration 0006 count for the unit only.
- **Exercises as work:** an assignment keeps a copy of the chosen exercises.
  Checking any exercise stores its `exercise_key`, and work is done when every
  key was tried. Answers in words cannot be marked, so "done" is not "right".
- **Quiz work** never uses unread questions: if too few approved ones are left,
  `/api/quizzes` answers 409 for that class instead of asking the AI.
- **Privacy:** signed-in mode is off by default and needs the school to confirm
  guardians' consent. The sign-in list shows only roster numbers and names.

## Request flow (example: create an academic year)

1. `api/routers/school.py` validates the JSON body (`AcademicYearIn`), checks the
   bearer token and the `school.manage` permission, and converts Ethiopian dates.
2. `application/school/academic.py` → `AcademicService.create_year` checks the
   permission again, builds a domain `AcademicYear` (which validates itself),
   and saves it in one transaction together with its audit entry.
3. `infrastructure/school/repositories.py` writes the rows.
4. Domain errors raised anywhere become one JSON shape in `api/errors.py`:
   `{"error": {"code": "...", "message": "...", "details": {...}}}`.

## Data and migrations

- **One SQLite file per school** (`data/assistant.db`). There is no database
  server to install or look after on a lab PC.
- Schema changes are **numbered migrations** in
  `infrastructure/db/migrations/`. They run automatically at start-up, each in
  one transaction, and are recorded in `schema_migrations`. **A migration is
  never edited after release: add a new file.**
- New tables use **UUID ids**, so data from several schools can later be
  combined (for example by a sync hub) without id collisions.
- Calendar dates are stored as ISO Gregorian dates. The Ethiopian calendar is
  applied when dates are entered or shown (`domain/calendar.py`).

- **Backups** use SQLite's online backup, so they are consistent while the app
  runs. A restore first saves the current database, then ends every session.
- **Retention:** activity older than the school's setting loses its student
  names in the daily work; marks stay.

## Security

- Staff passwords: scrypt with a per-password salt (`infrastructure/security.py`).
- Sessions: random bearer tokens. Only their SHA-256 is stored. They expire after 12 hours.
- Five wrong passwords lock an account for five minutes.
- Student PINs (4 digits) are hashed like passwords, shown once on the printed
  cards, and lock for five minutes after five wrong tries. Printing new cards
  replaces the PINs and ends the students' sessions (6 hours at most).
- Permissions are checked in the use cases, not only on the routes.
- Marks: only the subject's assigned teacher enters them; administrators cannot.
  Mark entries in the audit log use the roster number, not the name.
- A backup file from outside brings its own accounts, so only an administrator
  may restore one. The lab coordinator may restore those already on the computer.
- Every change to school data is written to `audit_log`.
- First-run setup is only allowed from the lab PC itself, or with `TEACHER_PIN`.
- **Transitional:** the existing teacher routes (`/api/teacher/*`) accept
  either a staff bearer token with the right permission, or the old shared
  `TEACHER_PIN`. Remove the PIN path once the teacher page signs staff in.

## Adding a feature

1. **Domain:** add or extend entities and rules in `domain/<area>/`. No I/O.
2. **Ports:** declare what the use case needs in `application/ports.py`.
3. **Use case:** a service in `application/<area>/` that starts with
   `require(actor, Permission.X)`, does its writes inside `ctx.tx.transaction()`,
   and records an audit entry.
4. **Migration:** a new numbered SQL file, if storage changes.
5. **Adapter:** implement the port in `infrastructure/<area>/`.
6. **Wiring:** register it in `container.py`.
7. **HTTP:** a router in `api/routers/`, with schemas in `api/schemas.py`.
8. **Tests:** domain tests (no database), use-case tests (in-memory SQLite,
   see `tests/school/conftest.py`), and API tests.

## Modules not yet moved into the layers

The student-side modules were written before this structure. They work and
are tested, and will move in small steps, each keeping the tests green:

| Module today | Target | Notes |
| --- | --- | --- |
| `db.py` (learning activity) | `infrastructure/learning/` behind ports | Already uses the shared `SQLiteEngine` and migrations |
| `assistant.py`, `practice.py` | `application/learning/` | Depend on `llm`, `index` and `translate` through ports |
| `llm.py`, `translate.py`, `index.py`, `ingest/` | `infrastructure/ai/`, `infrastructure/content/` | Already behind small interfaces (`LanguageModel`) |
| `curriculum.py`, `mathcheck.py`, `mathtext.py` | `domain/curriculum/`, `domain/maths/` | Pure logic already |
| Student and teacher routes in `app.py` | `api/routers/` | They already take the `Learner` and check class visibility |
| `static/app.js` (about 1,900 lines) | ES modules per view, like `static/admin/` | |
| Teacher view in `app.js` (`#teacher`, PIN) | `/admin` | Kept while schools move to staff accounts |

## Scaling path

| Need | How the structure supports it |
| --- | --- |
| Larger schools, more data | SQLite comfortably holds one school's data for years; repositories hide SQL, so moving to PostgreSQL means new adapters, not new use cases |
| Many schools (funders, education offices) | UUID ids and the audit log prepare for an optional sync hub that combines anonymous aggregates |
| More users at once | Non-AI school features never wait for the AI model; AI work moves to a background queue in a later step |
| New features (gradebook, question bank) | Each is a new area in `domain/`, `application/`, `infrastructure/` and `api/routers/`, following "Adding a feature" |
