// Class contests: a timed set of problems for one or more classes, with a live leaderboard.
// In exam mode the rest of the student page is closed while it runs.
// Times come with the server's "now", so countdowns follow the server's clock.

import { api } from "../api.js";
import { busy, confirmDialog, empty, field, h, input, pageHead, select, toast, when } from "../ui.js";
import { practiceButton } from "./practice.js";
import { myClasses, percent, printPages } from "./shared.js";

const LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
const PHASE = { upcoming: "Not started", running: "Running", ended: "Ended" };

export async function renderContests(id) {
  if (id === "new") return newContest();
  return id ? board(id) : list();
}

// ------------------------------------------------------------------------ list

async function list() {
  const [{ contests }, classes] = await Promise.all([api("/school/contests"), myClasses({ groups: true })]);
  const labels = Object.fromEntries(classes.map((c) => [c.id, c.label]));
  const head = pageHead("Contests", "A timed set of problems for your classes, with a leaderboard. In exam mode students can only see the contest until it ends.",
    h("a", { class: "btn primary", href: "#/contests/new" }, "New contest"));
  if (!contests.length) {
    return h("div", {}, head, empty("No contests yet. Choose problems from the question bank, set a time, and the contest opens and closes by itself.",
      h("a", { class: "btn primary", href: "#/contests/new" }, "New contest")), howItWorks());
  }
  return h("div", {}, head, h("section", { class: "card flush" }, h("table", { class: "table" },
    h("thead", {}, h("tr", {}, h("th", {}, "Contest"), h("th", {}, "Classes"), h("th", {}, "Starts"), h("th", {}, "Length"), h("th", {}, ""))),
    h("tbody", {}, contests.map((c) => h("tr", {},
      h("td", {}, h("a", { class: "link", href: `#/contests/${c.id}` }, c.title),
        c.exam_mode ? h("span", { class: "chip contest-exam" }, c.kind === "mock" ? "Mock exam" : "Exam") : null),
      h("td", {}, c.class_ids.map((id) => labels[id] || "–").join(", ")),
      h("td", {}, when(c.starts_at)),
      h("td", {}, `${c.duration_minutes} min · ${c.problems} problems`),
      h("td", {}, phaseBadge(c.phase))))))), howItWorks());
}

const phaseBadge = (phase) => h("span", { class: `chip contest-phase ${phase}` }, PHASE[phase]);

function howItWorks() {
  return h("section", { class: "card muted small" }, h("h2", {}, "How it works"),
    h("ol", {},
      h("li", {}, "Choose classes, a start time, a length and the problems: approved questions from the question bank."),
      h("li", {}, "Students who are signed in see the contest on their page and take it on any computer or phone."),
      h("li", {}, "Students can change an answer until they press Finish or the time is up. They learn what was right only when the contest ends."),
      h("li", {}, "If a student pressed Finish by mistake, open the contest and choose \"Let this student continue\"."),
      h("li", {}, "More problems right ranks higher; on a tie, the one who got them right sooner. Afterwards students can practise the problems again."),
      h("li", {}, "Exam mode closes the book, the assistant and quizzes for those classes while the contest runs.")));
}

// --------------------------------------------------------------------- new contest

async function newContest() {
  const [classes, { units }] = await Promise.all([myClasses({ groups: true }), api("/school/question-bank/units")]);
  const head = pageHead("New contest", "", h("a", { class: "btn", href: "#/contests" }, "Back"));
  if (!classes.length) return h("div", {}, head, empty("There are no classes for you yet."));

  const chosen = new Map();             // question id -> question, kept while switching units
  const classBoxes = classes.map((c) => h("label", { class: "check" },
    h("input", { type: "checkbox", value: c.id, "data-grade": c.grade }), " ", c.label));
  const unitSel = h("select", {});
  const pool = h("div", { class: "contest-pool" });
  const count = h("strong", {}, "0");
  let shown = [];

  const grades = () => new Set(classBoxes.map((b) => b.firstChild).filter((x) => x.checked).map((x) => x.dataset.grade));
  const fillUnits = () => {
    const gs = grades();
    const mine = units.filter((u) => !gs.size || gs.has(u.grade));
    unitSel.replaceChildren(...mine.map((u) => h("option", { value: u.id, disabled: !u.counts.approved },
      `${u.label} (${u.counts.approved} approved)`)));
    unitSel.value = mine.find((u) => u.counts.approved)?.id || "";
    loadUnit();
  };
  const update = () => { count.textContent = String(chosen.size); };
  const loadUnit = async () => {
    if (!unitSel.value) { pool.replaceChildren(h("p", { class: "muted" }, "No approved questions for these grades yet.")); return; }
    const r = await api(`/school/question-bank/units/${encodeURIComponent(unitSel.value)}/questions?status=approved`);
    shown = r.questions;
    pool.replaceChildren(...shown.map((q) => {
      const box = h("input", { type: "checkbox", checked: chosen.has(q.id), onchange: () => {
        if (box.checked) chosen.set(q.id, q); else chosen.delete(q.id);
        update();
      } });
      return h("label", { class: "contest-q" }, box, h("span", {}, q.question));
    }));
  };
  const pickRandom = () => {
    const n = Number(randomSel.value);
    const left = shown.filter((q) => !chosen.has(q.id)).sort(() => Math.random() - 0.5).slice(0, n);
    left.forEach((q) => chosen.set(q.id, q));
    update();
    loadUnit();
  };
  classBoxes.forEach((b) => b.firstChild.addEventListener("change", fillUnits));
  unitSel.addEventListener("change", loadUnit);

  const randomSel = select("", [3, 5, 10].map((n) => [n, `${n}`]), 5);
  const whenSel = select("when", [["0", "Now"], ["5", "In 5 minutes"], ["10", "In 10 minutes"], ["30", "In 30 minutes"], ["at", "At a time…"]], "5");
  const day = select("start_day", [["0", "Today"], ["1", "Tomorrow"], ...[2, 3, 4, 5, 6, 7].map((d) => [String(d), `In ${d} days`])], "0");
  const time = input("start_time", { type: "time", value: "09:00" });
  const at = h("div", { class: "grid2", hidden: true }, field("Day", day), field("Time", time, "By the school computer's clock."));
  whenSel.addEventListener("change", () => { at.hidden = whenSel.value !== "at"; });
  const minutes = select("duration_minutes", [10, 15, 20, 30, 40, 45, 60, 90, 120].map((m) => [m, `${m} minutes`]), 30);
  const exam = h("input", { type: "checkbox", checked: true });
  const title = input("title", { required: true, minlength: 3, maxlength: 80, placeholder: "e.g. Unit 2 contest" });
  const save = h("button", { class: "btn primary", type: "submit" }, "Set the contest");

  const form = h("form", { class: "card wide", onsubmit: (e) => {
    e.preventDefault();
    const class_ids = classBoxes.map((b) => b.firstChild).filter((x) => x.checked).map((x) => x.value);
    if (!class_ids.length) return toast("Choose at least one class.", "bad");
    if (chosen.size < 3) return toast("Choose at least 3 problems.", "bad");
    if (chosen.size > 40) return toast("A contest has at most 40 problems.", "bad");
    const body = { title: title.value.trim(), class_ids, question_ids: [...chosen.keys()],
      duration_minutes: Number(minutes.value), exam_mode: exam.checked };
    if (whenSel.value === "at") Object.assign(body, { start_day: Number(day.value), start_time: time.value });
    else body.starts_in_minutes = Number(whenSel.value);
    busy(save, async () => {
      const c = await api("/school/contests", { method: "POST", body });
      location.hash = `#/contests/${c.id}`;
    });
  } },
  field("Title", title),
  field("Classes", h("div", { class: "row wrap" }, classBoxes)),
  h("div", { class: "grid2" }, field("Starts", whenSel), field("Length", minutes)), at,
  h("label", { class: "check" }, exam, " ", h("strong", {}, "Exam mode"), " — ",
    h("span", { class: "muted" }, "while it runs, students of these classes see only the contest: no book, no assistant, no quizzes.")),
  h("h2", {}, "Problems"),
  h("div", { class: "grid2" }, field("Unit", unitSel),
    field("Add at random", h("div", { class: "row wrap" }, randomSel, h("button", { class: "btn", type: "button", onclick: pickRandom }, "Add")))),
  pool,
  h("p", { class: "muted small" }, "Chosen: ", count, " (3 to 40). Students see the options in a different order each."),
  h("div", { class: "actions" }, save));
  fillUnits();
  return h("div", {}, head, form);
}

// ------------------------------------------------------------------------ board

async function board(id) {
  const root = h("div", { class: "contest-board" });
  let c = await api(`/school/contests/${id}`);
  let offset = c.now - Date.now() / 1000;          // server clock minus this computer's
  let timer = null;
  const clock = h("span", { class: "contest-clock" });

  let shownOnce = false;                           // the page is built before it is on screen
  const tick = () => {
    if (!root.isConnected) { if (shownOnce) clearInterval(timer); return; }
    shownOnce = true;
    const now = Date.now() / 1000 + offset;
    const target = c.phase === "upcoming" ? c.starts_at : c.ends_at;
    const left = Math.max(0, Math.round(target - now));
    clock.textContent = c.phase === "ended" ? "" : `${c.phase === "upcoming" ? "Starts in" : "Ends in"} ${clockText(left)}`;
    if (left === 0 && c.phase !== "ended") refresh();
  };
  let refreshing = false;
  const refresh = async () => {
    if (refreshing) return;
    refreshing = true;
    try {
      const before = JSON.stringify({ ...c, now: 0 });
      c = await api(`/school/contests/${id}`);
      offset = c.now - Date.now() / 1000;
      if (JSON.stringify({ ...c, now: 0 }) !== before) draw();     // a button about to be pressed stays where it is
    } catch (err) {
      if (err.status === 404) { clearInterval(timer); location.hash = "#/contests"; }
    } finally { refreshing = false; }
  };
  let polled = 0;
  timer = setInterval(() => { tick(); if (c.phase !== "ended" && ++polled % 5 === 0) refresh(); }, 1000);

  const fullscreen = () => (document.fullscreenElement ? document.exitFullscreen() : root.requestFullscreen?.())?.catch?.(() => {});
  const draw = () => {
    const actions = [
      h("button", { class: "btn", onclick: fullscreen }, "Full screen"),
      h("button", { class: "btn", onclick: () => printBoard(c) }, "Print"),
      c.phase !== "ended" && c.can_manage ? h("button", { class: "btn", onclick: (e) => busy(e.currentTarget, async () => {
        await refresh();                           // how many are working right now
        const working = c.standings.filter((s) => !s.finished_at).length;
        const still = working === 1 ? ["1 ", "student is still working. "] : working ? [`${working} `, "students are still working. "]
          : c.standings.length ? ["Nobody is still working. "] : [];
        if (!await confirmDialog([...still, "End the contest now? Students can no longer answer, and they see the results."], "End now")) return;
        c = await api(`/school/contests/${id}/end`, { method: "POST" });
        draw();
      }) }, "End now") : null,
      c.phase === "upcoming" && c.can_manage ? h("button", { class: "link danger", onclick: (e) => busy(e.currentTarget, async () => {
        if (!await confirmDialog("Delete this contest?", "Delete")) return;
        await api(`/school/contests/${id}`, { method: "DELETE" });
        location.hash = "#/contests";
      }) }, "Delete") : null,
    ];
    root.replaceChildren(
      pageHead(c.title, `${c.classes.map((x) => x.label).join(", ")} · ${when(c.starts_at)} · ${c.duration_minutes} min · ${c.problem_list.length} problems${c.exam_mode ? " · Exam mode" : ""}`,
        h("a", { class: "btn", href: "#/contests" }, "Back"), ...actions),
      h("div", { class: "contest-top" }, phaseBadge(c.phase), clock,
        h("span", { class: "muted" }, `${c.standings.length} of ${c.students} students taking part`)),
      progress(c, (student, button) => busy(button, async () => {
        if (!await confirmDialog([student.name, ": ", "let this student go on answering until the time is up?"], "Let continue")) return;
        c = await api(`/school/contests/${id}/students/${student.student_id}/reopen`, { method: "POST" });
        draw();
      })),
      c.phase === "running" ? h("p", { class: "muted small contest-secret" },
        "The tables below show what is right. Do not let students see them before the end. Full screen leaves them out.") : null,
      h("div", { class: c.phase === "ended" ? "" : "contest-secret" }, standingsTable(c), problemTable(c)));
    tick();
  };
  draw();
  return root;
}

const clockText = (s) => {
  const hh = Math.floor(s / 3600), mm = Math.floor((s % 3600) / 60), ss = s % 60;
  const two = (n) => String(n).padStart(2, "0");
  return hh ? `${hh}:${two(mm)}:${two(ss)}` : `${mm}:${two(ss)}`;
};

/** Who has not started, who is working and who has handed in. Holds nothing secret: it may go on the board. */
function progress(c, onReopen) {
  if (c.phase === "upcoming") return null;
  const ended = c.phase === "ended";
  const name = (s, ...more) => h("li", {}, h("span", { class: "grow" }, s.name, " ", h("small", { class: "muted" }, s.class)), more);
  const answered = (s) => h("small", { class: "muted" }, `${s.answered}/${c.problem_list.length}`);
  const group = (label, rows) => h("section", { class: "card" }, h("h2", {}, h("span", { class: "contest-count" }, String(rows.length)), " ", label),
    h("ul", {}, rows));
  const working = c.standings.filter((s) => !s.finished_at), done = c.standings.filter((s) => s.finished_at);
  return h("div", { class: "contest-progress" },
    group(ended ? "Did not take part" : "Not started", c.not_started.map((s) => name(s))),
    group(ended ? "Worked until the end" : "Still working", working.map((s) => name(s, answered(s)))),
    group("Handed in", done.map((s) => name(s, answered(s), !ended && c.can_manage
      ? h("button", { class: "btn small-btn", onclick: (e) => onReopen(s, e.currentTarget) }, "Let this student continue") : null))));
}

function standingsTable(c) {
  if (!c.standings.length) {
    return h("section", { class: "card" }, h("h2", {}, "Leaderboard"),
      h("p", { class: "muted" }, c.phase === "upcoming" ? "Students appear here when they open the contest." : "Nobody has opened the contest yet."));
  }
  const cell = (s, n) => s.solved_problems.includes(n) ? h("td", { class: "contest-cell good", title: "Right" }, "✓")
    : s.wrong_problems.includes(n) ? h("td", { class: "contest-cell bad", title: "Wrong" }, "✗") : h("td", { class: "contest-cell" }, "·");
  // While it runs, the teacher sees right and wrong; students see it only at the end.
  return h("section", { class: "card flush" }, h("h2", { class: "pad" }, "Leaderboard"), h("div", { class: "scroll-x" }, h("table", { class: "table compact" },
    h("thead", {}, h("tr", {}, h("th", {}, "#"), h("th", {}, "Student"), h("th", {}, "Class"), h("th", {}, "Right"), h("th", { title: "Minutes from the start to each right answer, added up" }, "Time"),
      c.problem_list.map((p) => h("th", { class: "contest-cell" }, String(p.number))))),
    h("tbody", {}, c.standings.map((s) => h("tr", {},
      h("td", {}, String(s.rank)), h("td", {}, s.name), h("td", {}, s.class),
      h("td", {}, h("strong", {}, String(s.solved))), h("td", {}, `${s.penalty_minutes} min`),
      c.problem_list.map((_, n) => cell(s, n))))))));
}

function problemTable(c) {
  return h("section", { class: "card flush" }, h("h2", { class: "pad" }, "Problems"), h("table", { class: "table compact" },
    h("thead", {}, h("tr", {}, h("th", {}, ""), h("th", {}, "Question"), h("th", {}, "Right answer"), h("th", {}, "Got it right"), h("th", {}, "Most common wrong answer"), h("th", { class: "no-print" }, ""))),
    h("tbody", {}, c.problem_list.map((p) => h("tr", {},
      h("td", {}, h("strong", {}, String(p.number))),
      h("td", {}, p.question),
      h("td", {}, `${LETTERS[p.answer_index]}. ${p.options[p.answer_index]}`),
      h("td", {}, p.answered ? `${percent(p.percent)} (${p.correct}/${p.answered})` : "–"),
      h("td", {}, p.common_wrong === null || p.common_wrong === undefined ? "–"
        : `${LETTERS[p.common_wrong]}. ${p.options[p.common_wrong]} (${p.common_wrong_count})`),
      h("td", { class: "no-print" }, c.phase === "ended" && p.unit_id && p.answered && p.percent < 60
        ? c.classes.map((k) => practiceButton({ classId: k.id, unitId: p.unit_id }, c.classes.length > 1 ? ["Set practice", ` · ${k.label}`] : "Set practice")) : null))))));
}

function printBoard(c) {
  const page = h("div", { class: "print-pages contest-print" },
    h("h1", {}, c.title),
    h("p", {}, `${c.classes.map((x) => x.label).join(", ")} · ${when(c.starts_at)} · ${c.duration_minutes} min`),
    h("table", { class: "print-table" },
      h("thead", {}, h("tr", {}, h("th", {}, "#"), h("th", {}, "Student"), h("th", {}, "Class"), h("th", {}, "Right"), h("th", {}, "Time"))),
      h("tbody", {}, c.standings.map((s) => h("tr", {}, h("td", {}, String(s.rank)), h("td", {}, s.name), h("td", {}, s.class),
        h("td", {}, `${s.solved} / ${c.problem_list.length}`), h("td", {}, `${s.penalty_minutes} min`))))),
    h("h2", {}, "Problems"),
    h("table", { class: "print-table" },
      h("thead", {}, h("tr", {}, h("th", {}, ""), h("th", {}, "Question"), h("th", {}, "Answer"), h("th", {}, "Right"))),
      h("tbody", {}, c.problem_list.map((p) => h("tr", {}, h("td", {}, String(p.number)), h("td", {}, p.question),
        h("td", {}, p.options[p.answer_index]), h("td", {}, p.answered ? percent(p.percent) : "–"))))));
  printPages(page);
}
