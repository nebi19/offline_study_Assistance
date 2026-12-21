# Offline AI Study Assistant

A study assistant for Ethiopian Grade 7 and 8 Mathematics that runs **without
internet** on one school-lab computer. Students open it in a browser on any
lab PC or tablet and can:

- **read** the textbook by grade, unit and lesson, laid out as definitions, examples and exercises,
- **answer the textbook exercises** in the page (choose an option, tap True/False or type an answer) and get instant feedback,
- open the **original textbook page** (PDF) next to any lesson,
- see a **visual summary** of a unit: concept map, key formulas, flashcards for key terms and a worked example,
- **ask questions** and get short answers taken only from the textbook, with the unit, section and page shown, including follow-up questions,
- take a **5-question quiz** with scoring and explanations,
- switch to **game mode**: units become stops on a path and a lesson becomes a deck of short cards,
- switch between **English and Amharic**, light and dark, on a PC or a phone.

Teachers get a view of the most-asked questions and average quiz scores per
unit, can hide units from students, and can mark the right answers to
textbook exercises so students get a reliable check instead of the AI's guess.

Everything (the AI model, the search index, the database) lives on the lab
PC. No student data leaves the machine and students do not log in.

## Demo walkthrough

The screenshots below are from the running app (`docs/screenshots/`). Each
one has a short note on what it shows, which doubles as a script for a live
demo.

### 1. Pick a unit

![Home page with units by grade](docs/screenshots/01-home.png)

Units are grouped by grade. "Continue where you stopped" takes the student
back to their last lesson, and each card shows how much of the unit has been
read. Progress is kept in the browser, so students do not need an account.

### 2. Follow the lessons in order

![Lesson list of a unit](docs/screenshots/02-unit-lessons.png)

Each unit has four tabs: **Lessons, Summary, Ask, Quiz**. Lessons follow the
textbook's sections with their printed page numbers, and the next lesson to
read is highlighted.

### 3. Read a lesson

![Lesson reader with a highlighted definition](docs/screenshots/03-lesson-reader.png)

The textbook text is split into definitions, examples (with a "Show
solution" button) and exercises, instead of a wall of OCR text. The text
size can be changed, and every page marker opens that page of the real book.

### 4. Answer the textbook exercises

![Exercise questions with correct and incorrect feedback](docs/screenshots/04-exercise-feedback.png)

Exercise questions become answerable: options to choose, True/False
buttons, or a box to type in. The check comes from, in order of trust:
the **teacher's answer key**, a **calculator** for plain arithmetic and
set membership ("0 ∈ {0.5, 1.2, 4, 10}", "8 ∉ {1, 3, 5, …}"), and
otherwise the **AI**, which is clearly labelled as possibly wrong. Here the
teacher marked the right answers, so the feedback is definite.

### 5. See the whole unit at a glance

![Visual summary with overview and big ideas](docs/screenshots/05-summary.png)

![Flashcards and key formulas](docs/screenshots/06-summary-flashcards.png)

The summary has an overview, the big ideas per section, a concept map,
flashcards for key terms (tap to flip) and the key formulas, each with the
section and page it came from. Summaries are written during setup, so they
open instantly.

### 6. Ask the textbook

![Chat answer with textbook source and an off-topic refusal](docs/screenshots/07-ask.png)

Answers come only from the unit's textbook passages (retrieval-augmented
generation) and show where they came from. An off-topic question ("who won
the world cup?") gets a polite "not in your textbook" reply without calling
the model at all. Follow-up questions ("give me an example of it") keep the
last two turns of the conversation.

### 7. Open the real textbook page

![Textbook PDF opened at the lesson's page](docs/screenshots/08-textbook-pdf.png)

Any page marker or the "Open the textbook" button shows the original PDF at
the right page, so figures, tables and fractions the OCR could not read are
one tap away.

### 8. Game mode

![Units as stops on a path](docs/screenshots/09-game-journey.png)

![A lesson as a deck of cards](docs/screenshots/10-game-card.png)

For students who prefer to learn like a game: units are stops on a path,
and a lesson is cut into small cards (one definition, one example, one
question), with a progress bar and "Got it" / "I tried it" to move on.

### 9. Quiz

![Quiz question with options and progress](docs/screenshots/15-quiz.png)

The local model writes the quiz from the unit's passages, and every
question is checked before a student sees it (see [Quiz checking](#quiz-checking)).

### 10. Teacher view

![Teacher view with stats and per-unit table](docs/screenshots/11-teacher.png)

Totals of questions asked, questions not found in the textbook, quiz
attempts and the average score; per unit, the most-asked questions, a switch
to hide the unit, and a button to rewrite its summary. **Answer-key mode**
lets the teacher open any lesson and tap the right answer under each
exercise question.

### School administration (`/admin`)

Staff sign in at `http://<lab-pc>:8000/admin`. The first visit, on the lab PC
itself, runs a one-time setup that creates the school and the administrator.
From there the school:

- creates the **academic year** (Ethiopian calendar; two semesters by default),
  subjects and **classes** (e.g. 7A, 8B) with their homeroom teachers;
- adds **staff accounts** with roles (administrator, academic lead, teacher,
  homeroom teacher, lab coordinator) and assigns teachers to classes;
- **imports class lists** from Excel (*Save As → CSV UTF-8*; Amharic names and
  headers work). Every row is checked and shown before anything is saved;
- optionally turns on **PIN sign-in** (needs the school to confirm guardians'
  consent) and prints **sign-in cards**, 8 per A4 page;
- per class, chooses which **units** students can open, **sets work** (read a
  section, chosen textbook exercises, or a quiz, with an optional due date) and sees **who has
  done it** and how the class uses each unit;
- keeps a **question bank**: the AI drafts quiz questions, teachers approve,
  edit or write their own, and quizzes then open at once. A quiz set as work
  uses only approved questions (at least 3 per unit). While nobody uses the
  app, the AI writes more drafts by itself, up to 10 per unit; reviewers can
  turn that off;
- sees **insights** per textbook section (weak sections, what students ask,
  who has not been active), a page per student, and the **live class**;
- keeps **marks**: the academic lead sets the assessment plan (weights add up
  to 100%), the subject teacher types marks or uses app quizzes, submits, and
  the lead locks. Results print or export to Excel;
- looks after itself under **System**: health checks, a backup every day,
  copying to a USB stick, and restoring.

The administration pages have an Amharic menu and labels (the wording still
needs checking by a native speaker; long explanations are in English).

Students choose their class when they open the app (and, in PIN mode, find
their name and type their PIN). Work from the teacher appears at the top of
their page. Without a school set up, the app works as before.

### 11. Dark mode and phones

![Lesson in dark mode](docs/screenshots/12-dark-mode.png)

| Phone: home | Phone: exercise |
| --- | --- |
| ![Home page on a phone](docs/screenshots/13-phone-home.png) | ![Exercise on a phone](docs/screenshots/14-phone-exercise.png) |

### A two-minute live demo

1. Open a unit, then a lesson: point out the definitions and examples taken from the book.
2. Answer one exercise right and one wrong, and show the feedback.
3. Ask "What is a proper subset?", then "who won the world cup?" to show it stays on the textbook.
4. Open the Summary tab and flip a flashcard.
5. Switch on game mode and go through two cards.
6. Open the Teacher view and turn on answer-key mode.
7. Finish by unplugging the network cable: everything keeps working.

## How it works

```
 Browser (lab PCs, tablets)          One lab PC, no internet
 ┌──────────────────────┐   LAN   ┌──────────────────────────────────────────┐
 │ Lessons · Ask · Quiz │ ──────▶ │ FastAPI app  (studyassistant/app.py)     │
 │ Teacher view         │         │   ├─ search index: NumPy cosine search   │
 └──────────────────────┘         │   ├─ Ollama: qwen2.5:3b + nomic-embed    │
                                  │   ├─ NLLB-200: English → Amharic         │
                                  │   └─ SQLite: questions, quiz scores      │
                                  └──────────────────────────────────────────┘
```

1. **Import.** `studyassistant/ingest/pages.py` reads each textbook PDF page
   by page. Scanned pages (the Grade 7 book has no text layer) are read with
   RapidOCR, an offline OCR engine. `books.json` maps pages to units and
   sections, so every passage knows its printed page number.
2. **Index.** Sections are split into short passages and embedded with
   `nomic-embed-text`. The vectors are stored in one NumPy file; search is a
   cosine similarity, so no database server is needed.
3. **Ask (RAG).** The question is embedded, the closest passages *from the
   selected unit* are retrieved, and the local model answers from those
   passages only. The answer is streamed, with its sources.
4. **Stay on curriculum.** If no passage is close enough to the question, the
   model is not called at all and the student gets a polite "not in your
   textbook" message. The model can also signal that the passages do not
   contain the answer.
5. **Summaries.** The summary is built from several small model calls: one
   per section (key ideas, formulas, terms), one for the overview and one that
   rewrites a worked example found in the text. Each reply is constrained by a
   JSON schema and capped in length, and is retried once if unusable. Section
   titles and page numbers come from `books.json`, never from the model.
   Setup writes the summaries for every unit ahead of time, so students open
   them instantly. The page draws the concept map with a bundled copy of
   Mermaid.
6. **Quizzes.** Small models make arithmetic mistakes, so generated questions
   are checked before a student sees them (see below).
7. **Amharic.** Small local models cannot write usable Amharic, so the model
   answers in English and Meta's NLLB-200 translates it offline. Maths is
   swapped for placeholders before translation and restored afterwards, so a
   number or symbol can never be changed by the translator.

### Quiz checking

A 3B model often writes a good question and then marks the wrong answer
(for example "4 + (−8) = −12"). Each generated question therefore goes
through these checks, and the model writes a few spare questions so that
rejected ones can be replaced:

| Check | What it does |
| --- | --- |
| Stands alone | Questions that point at "the passage", "the table" or "the figure" are dropped. |
| Calculator | Used when all four options are numbers. If the question itself asks for a calculation ("What is 4 + (−8)?"), `mathcheck.py` evaluates it with a small safe parser (no `eval`) and the matching option becomes the answer key. The model's own `check` expression can only confirm the model's key, never change it. |
| Number property | "Which of these is a perfect square / prime / multiple of 6?" is tested option by option. The question is dropped unless exactly one option qualifies. |
| Blind answer | Other questions are answered again by the model without the key and without the textbook passages. The question is kept only if both agree, which also removes questions that cannot be answered without the page. |
| Explanation | An explanation that states wrong arithmetic is rebuilt from the checked expression, or the question is dropped. So is a question whose explanation works out a different option than the key. |
| Variety | No two questions with the same correct answer, and at most two from one passage. Passages that are exercise lists are not used. |

Strict checking means a quiz sometimes has fewer than 5 questions.

## Setup (once, with internet)

Requirements: Linux, Python 3.12+, about 8 GB RAM and 6 GB of disk. No GPU
is needed; the app uses the CPU by default.

```bash
# 1. Install Ollama (runs the AI model locally)
curl -fsSL https://ollama.com/install.sh | sh
#    No admin rights? Unpack the standalone build instead:
#    mkdir -p ~/.local/ollama && curl -L https://ollama.com/download/ollama-linux-amd64.tar.zst \
#      | tar --zstd -x -C ~/.local/ollama

# 2. Add the textbooks (see textbooks/README.md for the download commands)

# 3. Install everything else and build the search index
scripts/setup.sh
```

`setup.sh` installs the Python packages, downloads the two models
(`qwen2.5:3b`, 1.9 GB, and `nomic-embed-text`, 274 MB), reads the textbooks
builds the index and writes the unit summaries. The first run OCRs the
scanned Grade 7 book (about five minutes) and writes the summaries (2–3
minutes per unit, about 25 minutes for this demo's 11 units; skip with
`SKIP_SUMMARIES=1`). Later runs reuse both.

**Amharic (optional).** Download the translation model (620 MB) into
`models/nllb-600m-int8/`:

```bash
mkdir -p models/nllb-600m-int8 && cd models/nllb-600m-int8
for f in config.json model.bin sentencepiece.bpe.model shared_vocabulary.txt; do
  curl -LO "https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8/resolve/main/$f"
done
```

Without it, the app still runs and the Amharic button only changes the
interface language. NLLB-200 is licensed CC-BY-NC 4.0 (non-commercial use).

## Run (offline)

```bash
scripts/start.sh
```

The script prints the addresses to open, for example `http://localhost:8000`
on the lab PC and `http://192.168.1.20:8000` from other computers and
tablets on the lab network. Unplug the network cable and it keeps working.

### Start with the computer

```bash
scripts/install_service.sh            # asks for the computer's password
scripts/install_service.sh --print    # only show what it would install
scripts/install_service.sh --remove   # undo (keeps all data)
```

The app then starts when the lab PC turns on and again after a crash
(systemd). Put settings such as `TEACHER_PIN=1234` in `data/service.env`.

### Backups

The app saves a copy of its database every day in `data/backups/` and keeps
two weeks. That does not help if the PC breaks, so **copy one to a USB stick
every week** (*System → Copy to a USB stick*). On a new computer, install the
app, open `/admin` and choose to restore a backup instead of setting up a school.
Backups hold students' names and marks: keep the stick locked away. A deleted
student stays in older backups until those are replaced.

### Try it with a sample school

`scripts/demo.sh` starts a separate copy on port 8001 with invented staff,
students, quiz results and marks. It never touches the real school's data.

Options (environment variables):

| Variable | Default | Meaning |
| --- | --- | --- |
| `PORT` | `8000` | Port of the web app |
| `TEACHER_PIN` | not set | If set, the old teacher view (`#teacher`) asks for this PIN, and `/admin` setup can be run from another computer with it |
| `CHAT_MODEL` | `qwen2.5:3b` | Any Ollama chat model |
| `NUM_GPU` | `0` | `0` = CPU only. `auto` lets Ollama use a GPU |
| `MIN_SCORE` | `0.62` | How close a passage must be to count as "in the textbook" |
| `CONTEXT_CHARS` | `1800` | Passage text sent with a question. More is better grounded but slower |
| `TRANSLATE_QUIZZES` | `0` | `1` = translate quizzes to Amharic (quality is poor, see Known limits) |

## Adding content

**A lesson (teachers).** Drop a Markdown file in `lessons/` and run
`scripts/setup.sh` again. The file starts with a short header:

```markdown
---
grade: 7
unit: 8
unit_title: Linear Inequalities
section: 8.1
section_title: Solving linear inequalities
---

Lesson text here …
```

`lessons/g7-linear-inequalities.md` is an example.

**A textbook.** Put the PDF in `textbooks/` and describe it in `books.json`:
its units and sections with the printed start page of each (from the table
of contents), and `page_offset` (PDF page number minus printed page number).

## Content in this demo

| Book | Units | Notes |
| --- | --- | --- |
| Mathematics Student Textbook, Grade 7 (new curriculum, Addis Ababa City Administration Education Bureau) | 7 units, 34 sections | Scanned PDF, read with OCR |
| Mathematics Student Textbook, Grade 8 (Ministry of Education, GEQIP edition) | 7 units, 25 sections | Old curriculum. 32 pages of a civics book are removed from the download (see `textbooks/README.md`) |
| Teacher lesson: Linear Inequalities | 1 section | Example of a Markdown lesson |

The textbook PDFs are copyrighted and are **not** in this repository. See
`textbooks/README.md` for where to download them.

## Speed

Measured on a laptop CPU (AMD Ryzen, 16 threads, GPU not used). A typical
lab PC will be slower.

| Feature | Time |
| --- | --- |
| Answer: first words | 3.5–9 s over 8 new questions (English and Amharic) |
| "Not in your textbook" reply | under 1 s (the model is not called) |
| Quiz (written and checked) | 2–3.5 min, 2–5 questions |
| Unit summary | instant (written during setup); 1.5–2.5 min to write one |
| A question asked before | instant (answers are cached per unit and language) |
| Exercise check | instant with a teacher's answer key or the calculator; a few seconds with the AI |

The CPU reads about 95 tokens of prompt per second, so the wait for an
answer is mostly the model reading the retrieved passages. The app
therefore sends only the best passages that fit in 1,800 characters
(usually two). With four passages the first words took 13–17 s.

The model is kept in memory between questions and loaded when the server
starts, so the first student does not wait for it.

## Known limits

- **Quizzes are short and uneven.** The checks reject many questions, so
  a quiz can have 2–4 questions instead of 5 (2 for the Grade 7 area unit
  in the last run). A question with more than one defensible option can
  still get through when the options are not plain numbers.
- **Quizzes are in English.** Translated quizzes read badly, so the Amharic
  interface shows English quizzes with a note. Amharic answers, summaries
  and the interface work.
- **Summaries are only as good as the first 2,400 characters of each
  section**, and the worked example is sometimes a multi-part one.
- **OCR and formulas.** The Grade 7 book is a scan. OCR reads its text well
  but loses the layout of fractions and some symbols, and figures are not
  read at all. Questions about a diagram cannot be answered.
- **Small model.** A 3B model sometimes writes a weak or awkward quiz
  question. The checks above remove wrong answer keys, not dull questions. Units
  with approved questions in the school's question bank avoid this.
- **Amharic quality.** Translation is understandable but not polished, and
  mathematical terms are not always the ones Ethiopian textbooks use.
  Students can ask in Amharic only if the question matches English textbook
  text closely enough; asking in English works better.
- **Exercise layout.** The book prints short exercise items in columns
  (a, c, e beside b, d, f), and the extracted text comes out row by row. The
  page puts them back in order, but a few pages with many powers, roots and
  fractions are too scrambled to rebuild; those items point to the textbook
  page instead. The AI's check of an exercise answer can be wrong, which is
  why the teacher's answer key always wins.
- **Grade 8** is from the earlier curriculum; no new-curriculum copy was found.
- **One model at a time.** Ten students asking at once will queue.

## Development

```bash
uv sync
uv run pytest          # 261 tests; they use a fake model, so no Ollama needed
```

| Path | What it is |
| --- | --- |
| `studyassistant/ingest/pages.py` | PDF text and OCR, with page numbers |
| `studyassistant/curriculum.py` | Units, sections, passages; Markdown lessons |
| `studyassistant/index.py` | Embedding index and search |
| `studyassistant/assistant.py` | Ask, summary and quiz logic |
| `studyassistant/mathcheck.py` | Safe calculator for checking quiz answers |
| `studyassistant/practice.py` | Checks answers to textbook exercises (teacher key, calculator, model) |
| `studyassistant/mathtext.py` | LaTeX to plain maths symbols |
| `studyassistant/translate.py` | Offline English → Amharic |
| `studyassistant/llm.py` | Ollama client |
| `studyassistant/db.py` | SQLite: teacher log, answer cache, answer keys |
| `studyassistant/app.py` | HTTP API (student and teacher routes) |
| `studyassistant/domain/`, `application/`, `infrastructure/`, `api/` | School module in clean-architecture layers; see `ARCHITECTURE.md` |
| `studyassistant/prepare.py` | Writes all unit summaries ahead of time |
| `static/` | The web page: plain HTML, CSS and JavaScript, no build step; Inter font and Mermaid bundled for offline use |
| `docs/screenshots/` | Screenshots used in this README |
