// Syllabus coverage: a teacher ticks the textbook sections a class was taught; the plan (spread
// evenly over the school year, or by finish dates set per unit) tells who is behind.
// The first tab lists every class the person may see, most behind first.

import { api, can, hasRole } from "../api.js";
import { busy, ecDateInput, ecLabel, empty, field, formDialog, h, pageHead, toast } from "../ui.js";
import { classTabs, myClasses, pickClass } from "./shared.js";

const STATUS = {
  behind: "Behind",
  on_track: "On track",
  ahead: "Ahead",
  not_started: "Not started marking",
};

export async function renderCoverage(classId) {
  const classes = await myClasses({ groups: true });
  if (!classes.length) return h("div", {}, pageHead("Syllabus coverage"), empty("There are no classes for you yet."));
  const all = classId === "all" || (!classId && hasRole("admin", "academic_lead"));
  const section = all ? null : pickClass(classes, classId);
  const tabs = classTabs([{ id: "all", label: "All classes" }, ...classes], section?.id || "all", "coverage");
  return section ? renderClass(section, tabs) : renderAll(tabs);
}

const printButton = () => h("button", { class: "btn no-print", onclick: () => window.print() }, "Print");
const chip = (status) => h("span", { class: `cov-chip ${status}` }, STATUS[status]);

/** "3 sections · about 2 weeks", for a class that is behind or ahead. */
function distance(p) {
  if (p.status !== "behind" && p.status !== "ahead") return null;
  const n = Math.abs(p.taught - p.expected);
  return h("span", {}, String(n), " ", n === 1 ? "section" : "sections", " · ", "about", " ", String(p.weeks), " ", p.weeks === 1 ? "week" : "weeks");
}

/** How much is taught, with a mark where the plan expects the class to be today. */
const bar = (p) => h("span", { class: "cov-bar", "aria-hidden": "true" },
  h("i", { style: `width:${p.percent}%` }), h("b", { style: `left:${p.expected_percent}%` }));

// ------------------------------------------------------------- all classes

async function renderAll(tabs) {
  const { classes } = await api("/school/coverage");
  const head = pageHead("Syllabus coverage", "How far each class is in the textbook, against the plan for today.", printButton());
  if (!classes.length) return h("div", {}, head, tabs, empty("None of these classes has a textbook in the app yet."));
  return h("div", {}, head, tabs,
    h("section", { class: "card flush" }, h("div", { class: "scroll-x" }, h("table", { class: "table cov-table" },
      h("thead", {}, h("tr", {}, ["Class", "Status", "Taught", "Expected by today", "Last marked"].map((t) => h("th", {}, t)))),
      h("tbody", {}, classes.map((c) => h("tr", {},
        h("td", {}, h("a", { class: "link", href: `#/coverage/${c.class.id}` }, c.class.label)),
        h("td", {}, chip(c.status), h("div", { class: "muted small" }, distance(c))),
        h("td", { class: "nowrap" }, bar(c), ` ${c.percent}%`),
        h("td", {}, `${c.expected_percent}%`),
        h("td", {}, c.last_marked_on ? ecLabel(c.last_marked_on) : "—"))))))),
    h("p", { class: "muted small cov-note" }, "Most behind first. The line on each bar shows where the plan expects the class to be today. Up to one week from the plan counts as on track."));
}

// --------------------------------------------------------------- one class

async function renderClass(section, tabs) {
  const path = `/school/coverage/classes/${section.id}`;
  let data = await api(path);
  const head = pageHead("Syllabus coverage", `${section.label} · ${ecLabel(data.today)}`, printButton());
  if (!data.units.length) {
    return h("div", {}, head, tabs, empty(data.hidden_units.length
      ? "All units are hidden for this class. Show them in Class work first."
      : "There is no textbook for this grade in the app yet."));
  }
  const editable = can("units.manage");
  // Units finished before today's visit are folded, so the page opens near the next lesson.
  const folded = new Set(data.units.filter((u) => u.sections.every((s) => s.taught)).map((u) => u.id));
  const body = h("div", {});

  /** Save a change, show the answer in place and keep the keyboard where it was. */
  const change = (url, method, message, focusId) => busy(null, async () => {
    data = await api(`${path}/${url}`, { method, body: method === "PUT" ? {} : undefined });
    draw();
    if (focusId) document.getElementById(focusId)?.focus({ preventScroll: true });
    if (message) toast(message);
  });
  /** From a dialog: an error is shown there and keeps it open. */
  const saveDay = async (url, date) => {
    if (!date) throw new Error("Choose the day, month and year");
    data = await api(`${path}/${url}`, { method: "PUT", body: { date } });
    draw();
  };
  const sectionUrl = (s) => `sections/${encodeURIComponent(s.id)}`;
  const unitUrl = (u, what) => `units/${encodeURIComponent(u.id)}/${what}`;

  const askDay = (s) => formDialog(`${s.number} ${s.title}`, [
    field("Day it was taught", ecDateInput("date", (s.taught?.on || data.today).ec)),
  ], (d) => saveDay(sectionUrl(s), d.date));

  const askWholeUnit = (u) => {
    const left = u.sections.filter((s) => !s.taught).length;
    formDialog(`Unit ${u.number}: ${u.title}`, [
      h("p", {}, left === 1 ? "The last section will be marked as taught." : ["All sections still open will be marked as taught:", ` ${left}`]),
      field("Day it was finished", ecDateInput("date", data.today.ec)),
    ], (d) => saveDay(unitUrl(u, "taught"), d.date), "Mark as taught");
  };

  const askFinishDate = (u) => formDialog(`Unit ${u.number}: ${u.title}`, [
    field("Planned finish date", ecDateInput("date", u.finish_on.ec),
      "The units after it are spread again over the days that are left."),
    u.own_date ? h("button", { class: "link", type: "button", onclick: (e) => {
      e.target.closest("dialog").close();
      change(unitUrl(u, "finish-date"), "PUT", "Back to the automatic date.");
    } }, "Use the automatic date again") : null,
  ], (d) => saveDay(unitUrl(u, "finish-date"), d.date));

  const sectionRow = (s) => {
    const id = `cov-${s.id}`;
    return h("li", { class: s.taught ? "taught" : "" },
      h("button", { class: "cov-tick", type: "button", id, "aria-pressed": String(!!s.taught), disabled: !editable,
        onclick: () => change(sectionUrl(s), s.taught ? "DELETE" : "PUT", "", id) },
        h("span", { class: "cov-box", "aria-hidden": "true" }, s.taught ? "✓" : ""),
        h("span", {}, `${s.number} ${s.title}`)),
      h("span", { class: "cov-when muted small" },
        s.taught ? h("span", {}, "Taught", ` ${ecLabel(s.taught.on)}${s.taught.by ? ` · ${s.taught.by}` : ""}`)
          : h("span", {}, "Planned by", ` ${ecLabel(s.due_on)}`),
        s.lesson_plan_id ? h("a", { class: "link no-print", href: `#/plans/${s.lesson_plan_id}` }, "Lesson plan") : null,
        editable ? h("button", { class: "link no-print", type: "button", "aria-label": `Another day: ${s.number} ${s.title}`,
          onclick: () => askDay(s) }, s.taught ? "Change day" : "Another day") : null));
  };

  const unitCard = (u) => {
    const done = u.sections.filter((s) => s.taught).length;
    const complete = done === u.sections.length;
    return h("section", { class: `card cov-unit${folded.has(u.id) ? " folded" : ""}` },
      h("header", {},
        h("div", { class: "grow" }, h("h2", {}, `Unit ${u.number}: ${u.title}`),
          h("p", { class: "muted small" }, h("strong", {}, `${done}/${u.sections.length}`), " ", "taught", " · ",
            u.own_date ? "Finish by (set by a teacher)" : "Finish by", ` ${ecLabel(u.finish_on)} `,
            editable ? h("button", { class: "link no-print", type: "button", onclick: () => askFinishDate(u) }, "Change date") : null)),
        folded.has(u.id) ? h("button", { class: "btn small-btn no-print", type: "button", onclick: () => { folded.delete(u.id); draw(); } }, "Show sections")
          : editable && !complete ? h("button", { class: "btn small-btn no-print", type: "button", onclick: () => askWholeUnit(u) }, "Whole unit taught") : null),
      h("ul", { class: "cov-list" }, u.sections.map(sectionRow)));
  };

  function draw() {
    const p = data.progress;
    body.replaceChildren(
      h("section", { class: "card cov-summary" },
        h("div", { class: "row wrap" }, chip(p.status), h("strong", {}, distance(p))),
        bar(p),
        h("div", { class: "row wrap cov-numbers" },
          h("span", {}, "Taught", ": ", h("strong", {}, `${p.taught}/${p.total}`), ` (${p.percent}%)`),
          h("span", {}, "Expected by today", ": ", h("strong", {}, `${p.expected}/${p.total}`), ` (${p.expected_percent}%)`)),
        h("p", { class: "muted small no-print" }, p.status === "not_started"
          ? "Nothing is marked yet. For units already finished, press “Whole unit taught”. Then tap each section after you teach it."
          : "Tap a section when you have taught it. Tap again to undo.")),
      ...data.units.map(unitCard));
    if (data.hidden_units.length) {
      body.append(h("p", { class: "muted small" }, "Hidden for this class, so not counted:", " ",
        data.hidden_units.map((u) => `Unit ${u.number}: ${u.title}`).join(", ")));
    }
  }
  draw();
  return h("div", {}, head, tabs, body);
}
