// Grade 8 exam readiness: a countdown to the exam, each student's readiness over all Grade 7 and 8
// units (work from last year's class counts too), and mock exams set in one step.
//
// Readiness is the app's own estimate from practice, not a prediction of the official result.

import { api, can } from "../api.js";
import { ecDateInput, ecLabel, empty, field, formDialog, h, input, pageHead, select, toast } from "../ui.js";
import { practiceButton } from "./practice.js";
import { classTabs, currentYear, myClasses, pickClass } from "./shared.js";

const VERDICTS = [
  ["ready", "Ready", "75% or more right across the units practised"],
  ["almost", "Almost", "50 to 74% right"],
  ["not_yet", "Not yet", "Less than half right"],
  ["too_little", "Too little practice", "Fewer than 6 in 10 exam units practised: too early to tell"],
];
const VERDICT = Object.fromEntries(VERDICTS.map(([id, label, hint]) => [id, { label, hint }]));

export function countdown(exam) {
  if (!exam) return "";
  if (exam.days_left > 1) return `${exam.days_left} days to the exam`;
  if (exam.days_left === 1) return "The exam is tomorrow";
  if (exam.days_left === 0) return "The exam is today";
  return "The exam date has passed";
}

export async function renderReadiness(classId) {
  const [all, settings] = await Promise.all([myClasses({ groups: true }), api("/school/readiness")]);
  const classes = all.filter((c) => c.grade === "8");
  const examCard = renderExamDate(settings);
  if (!classes.length) {
    return h("div", {}, pageHead("Exam readiness"), examCard,
      empty("There are no Grade 8 classes for you. Readiness is shown for Grade 8 classes, from all their Grade 7 and 8 work."));
  }
  const section = pickClass(classes, classId);
  const data = await api(`/school/readiness/classes/${section.id}`);
  const units = Object.fromEntries(data.units.map((u) => [u.id, u]));
  const unitName = (id) => (units[id] ? `G${units[id].grade} U${units[id].number}` : "");
  const unitTitle = (id) => (units[id] ? `Grade ${units[id].grade}, Unit ${units[id].number}: ${units[id].title}` : "");

  const counts = Object.fromEntries(VERDICTS.map(([id]) => [id, data.students.filter((s) => s.verdict === id).length]));
  // Units most students still need: where the class should revise together.
  const need = {};
  data.students.forEach((s) => s.to_work_on.forEach((id) => { need[id] = (need[id] || 0) + 1; }));
  const revise = Object.entries(need).sort((a, b) => b[1] - a[1]).slice(0, 4);

  const head = pageHead("Exam readiness", `${section.label} · ${data.students.length} students · ${data.units.length} exam units`,
    can("units.manage") ? h("button", { class: "btn primary no-print", onclick: () => newMock(section, settings) }, "Set a mock exam") : null,
    h("button", { class: "btn no-print", onclick: () => window.print() }, "Print"));

  const summary = h("div", { class: "ready-summary" }, VERDICTS.map(([id, label, hint]) =>
    h("div", { class: `ready-tile ${id}`, title: hint }, h("strong", {}, String(counts[id])), h("span", {}, label))));

  const table = data.students.length ? h("table", { class: "table compact ready-table" },
    h("thead", {}, h("tr", {},
      h("th", {}, "Student"), h("th", {}, "Readiness"), h("th", { title: "Right answers, averaged over the units practised" }, "Score"),
      h("th", { title: "Exam units with at least 3 answers" }, "Units practised"), h("th", {}, "Last mock"),
      h("th", {}, "Work on"))),
    h("tbody", {}, data.students.map((s) => h("tr", {},
      h("td", {}, h("a", { class: "link", href: `#/student/${s.id}` }, `${s.roster_no}. ${s.full_name}`)),
      h("td", {}, h("span", { class: `ready-chip ${s.verdict}`, title: VERDICT[s.verdict].hint }, VERDICT[s.verdict].label)),
      h("td", {}, s.score === null ? "—" : `${s.score}%`),
      h("td", {}, h("span", { class: "ready-bar", title: `${s.coverage}%` }, h("i", { style: `width:${s.coverage}%` })),
        ` ${s.units_counted}/${s.units}`),
      h("td", {}, s.latest_mock ? h("span", { title: s.latest_mock.title }, `${s.latest_mock.right}/${s.latest_mock.total}`) : "—"),
      h("td", { class: "small" }, s.to_work_on.map((id) => h("span", { class: "ready-unit", title: unitTitle(id) }, unitName(id)))))))) : null;

  const mocks = data.mocks.length ? h("section", { class: "card" }, h("h2", {}, "Mock exams"),
    h("ul", { class: "plain" }, data.mocks.map((m) => h("li", {},
      h("a", { class: "link", href: `#/contests/${m.id}` }, m.title), " · ",
      h("span", { class: "muted" }, `${m.problems} questions, ${m.duration_minutes} minutes · ${
        { upcoming: "not started", running: "running now", ended: "ended" }[m.phase]}`))))) : null;

  return h("div", {}, head, classTabs(classes, section.id, "readiness"), examCard, summary,
    revise.length ? h("section", { class: "card notice" }, h("h2", {}, "Revise together"),
      h("p", { class: "muted small" }, "The units most students in this class still need to work on."),
      h("ul", {}, revise.map(([id, n]) => h("li", {}, h("strong", {}, unitTitle(id)), ` — ${n} of ${data.students.length} students `,
        can("units.manage") && units[id]?.grade === section.grade ? practiceButton({ classId: section.id, unitId: id }) : null)))) : null,
    table ? h("section", { class: "card flush" }, h("div", { class: "scroll-x" }, table)) : empty("This class has no students yet."),
    mocks,
    h("p", { class: "muted small" }, "Readiness pools every quiz, textbook exercise, contest and mock exam answer in the Grade 7 and Grade 8 units, from all the classes a student has been in. Each unit counts the same. It is this app's estimate from practice, not the official pass mark."));
}

function renderExamDate(settings) {
  const exam = settings.exam;
  const text = exam ? h("span", {}, h("strong", {}, countdown(exam)), h("span", { class: "muted" }, ` · ${ecLabel(exam)}`))
    : h("span", { class: "muted" }, "The exam date is not set yet. Students see a countdown once it is.");
  return h("section", { class: "card ready-exam" }, h("div", { class: "row wrap" }, text,
    can("school.manage") ? h("button", { class: "btn small no-print", onclick: () => setExamDate(exam) }, exam ? "Change the date" : "Set the exam date") : null));
}

async function setExamDate(exam) {
  const year = await currentYear();
  formDialog("Grade 8 exam date", [
    field("Date of the first exam paper", ecDateInput("date", exam?.date || "", { year: year?.ec_year }),
      "Students and teachers see the days left. Leave empty to remove it."),
  ], async (d) => {
    await api("/school/readiness/exam-date", { method: "PUT", body: { date: d.date || null } });
    toast("Exam date saved.");
    window.dispatchEvent(new HashChangeEvent("hashchange"));
  }, "Save");
}

function newMock(section, settings) {
  const [low, high] = settings.mock_count;
  const max = Math.min(high, settings.questions);
  if (max < low) {
    toast(`A mock exam needs at least ${low} approved questions in the Grade 7 and 8 units. The question bank has ${settings.questions}.`, "bad");
    return;
  }
  const sizes = [10, 20, 30, 40, 50, 60].filter((n) => n >= low && n <= max);
  if (!sizes.includes(max) && max < 60) sizes.push(max);
  const empties = settings.units.filter((u) => !u.questions);
  const whenSel = select("when", [["5", "In 5 minutes"], ["30", "In 30 minutes"], ["at", "At a time…"]], "at");
  const day = select("start_day", [["0", "Today"], ["1", "Tomorrow"], ...[2, 3, 4, 5, 6, 7].map((d) => [String(d), `In ${d} days`])], "1");
  const time = input("start_time", { type: "time", value: "08:30" });
  const at = h("div", { class: "grid2" }, field("Day", day), field("Time", time, "By the school computer's clock."));
  whenSel.addEventListener("change", () => { at.hidden = whenSel.value !== "at"; });
  formDialog(`Mock exam for ${section.label}`, [
    field("Title", input("title", { required: true, minlength: 3, maxlength: 80, value: "Grade 8 mock exam" })),
    h("div", { class: "grid2" },
      field("Questions", select("count", sizes.map((n) => [n, `${n} questions`]), sizes.includes(40) ? 40 : sizes[sizes.length - 1])),
      field("Length", select("duration_minutes", [30, 45, 60, 90, 120].map((m) => [m, `${m} minutes`]), 60))),
    field("Starts", whenSel), at,
    h("p", { class: "muted small" }, `Questions are picked evenly from all Grade 7 and 8 units, from the ${settings.questions} approved questions in the bank. `,
      "It runs in exam mode: while it runs, students see only the exam.",
      empties.length ? h("span", {}, ` ${empties.length} units have no approved questions yet, so they are left out.`) : ""),
  ], async (d) => {
    const body = { title: d.title.trim(), class_ids: [section.id], count: Number(d.count), duration_minutes: Number(d.duration_minutes) };
    if (whenSel.value === "at") Object.assign(body, { start_day: Number(day.value), start_time: time.value });
    else body.starts_in_minutes = Number(whenSel.value);
    const c = await api("/school/readiness/mocks", { method: "POST", body });
    location.hash = `#/contests/${c.id}`;
  }, "Set the mock exam");
}
