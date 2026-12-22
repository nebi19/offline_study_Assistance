// Mastery grid: every student of a class against every unit, coloured by how well they know it.
// A cell pools the student's quizzes (best attempt), textbook exercises and contest answers in the unit.
// Colours come with a letter as well, for colour-blind teachers and black-and-white printers.
//
// From the grid the teacher acts: pick students (or press a unit to pick those struggling in it)
// and set them practice that only they see; or make 1-to-5 groups for the class.

import { api } from "../api.js";
import { ecDateInput, empty, field, formDialog, h, input, pageHead, select, toast } from "../ui.js";
import { classTabs, currentYear, myClasses, pickClass } from "./shared.js";

const LEVELS = [
  ["mastered", "Mastered", "M", "80% or more right, on at least 5 answers"],
  ["practising", "Practising", "P", "50 to 79% right"],
  ["struggling", "Struggling", "S", "Less than half right, on at least 3 answers"],
  ["started", "Started", "·", "Read some lessons, or fewer than 3 answers"],
  ["not_started", "Not started", "", "Nothing read or answered yet"],
];
const LEVEL = Object.fromEntries(LEVELS.map(([id, label, mark, hint]) => [id, { label, mark, hint }]));

export async function renderMastery(classId) {
  const classes = await myClasses({ groups: true });
  if (!classes.length) return h("div", {}, pageHead("Mastery grid"), empty("There are no classes for you yet."));
  const section = pickClass(classes, classId);
  const data = await api(`/school/classes/${section.id}/mastery`);
  const head = pageHead("Mastery grid", `${section.label} · ${data.students.length} students · ${data.units.length} units`,
    h("a", { class: "btn no-print", href: `#/groups/${section.id}` }, "1-to-5 groups"),
    h("button", { class: "btn no-print", onclick: () => window.print() }, "Print"));
  if (!data.students.length || !data.units.length) {
    return h("div", {}, head, classTabs(classes, section.id, "mastery"),
      empty(data.students.length ? "This class has no units to show." : "This class has no students yet."));
  }

  const n = data.students.length;
  const hardest = data.units
    .map((u, i) => ({ u, i, worked: n - u.counts.not_started, behind: u.counts.struggling }))
    .filter((x) => x.behind >= 2 || (x.worked >= 3 && x.behind / x.worked >= 0.3))
    .sort((a, b) => b.behind - a.behind).slice(0, 3);

  const detail = (c) => {
    const parts = [];
    if (c.quiz[1]) parts.push(`Quiz ${c.quiz[0]}/${c.quiz[1]}`);
    if (c.exercises[1]) parts.push(`Exercises ${c.exercises[0]}/${c.exercises[1]}`);
    if (c.contests[1]) parts.push(`Contests ${c.contests[0]}/${c.contests[1]}`);
    parts.push(`Read ${c.read[0]}/${c.read[1]}`);
    return parts.join(" · ");
  };

  // ---- choosing students
  const chosen = new Set();
  let focusUnit = null;                     // the unit last pressed: the practice is about it
  const boxes = new Map();
  const bar = h("div", { class: "mastery-bar no-print", hidden: true });
  const update = () => {
    boxes.forEach((box, id) => { box.checked = chosen.has(id); });
    bar.hidden = !chosen.size;
    bar.replaceChildren(
      h("strong", {}, `${chosen.size} chosen`),
      h("button", { class: "btn primary", onclick: () => assignPractice(section, data, [...chosen], focusUnit) }, "Set practice for them"),
      h("button", { class: "link", onclick: () => { chosen.clear(); update(); } }, "Clear"));
  };
  const pickUnit = (i) => {
    focusUnit = data.units[i];
    chosen.clear();
    data.students.forEach((s) => { if (s.cells[i].level === "struggling") chosen.add(s.id); });
    if (!chosen.size) data.students.forEach((s) => { if (["practising", "started"].includes(s.cells[i].level)) chosen.add(s.id); });
    if (!chosen.size) toast(`Nobody is struggling with Unit ${focusUnit.number}.`);
    update();
  };

  const table = h("table", { class: "table compact mastery" },
    h("thead", {}, h("tr", {},
      h("th", { class: "sticky" }, "Student"),
      data.units.map((u, i) => h("th", { class: "mastery-unit" },
        h("button", { class: "mastery-unit-btn", type: "button", title: `Unit ${u.number}: ${u.title}\nPress to choose the students struggling with it`,
          onclick: () => pickUnit(i) }, `U${u.number}`))),
      h("th", { title: "Units mastered" }, "M"))),
    h("tbody", {}, data.students.map((s) => {
      const box = h("input", { type: "checkbox", class: "no-print", "aria-label": `Choose ${s.full_name}`,
        onchange: () => { if (box.checked) chosen.add(s.id); else chosen.delete(s.id); update(); } });
      boxes.set(s.id, box);
      return h("tr", {},
        h("th", { class: "sticky" }, h("label", { class: "mastery-name" }, box,
          h("a", { class: "link", href: `#/student/${s.id}` }, `${s.roster_no}. ${s.full_name}`))),
        s.cells.map((c, i) => h("td", { class: `mastery-cell ${c.level}`,
          title: `${s.full_name} · Unit ${data.units[i].number}: ${LEVEL[c.level].label}\n${detail(c)}` },
          LEVEL[c.level].mark)),
        h("td", {}, h("strong", {}, String(s.cells.filter((c) => c.level === "mastered").length))));
    })),
    h("tfoot", {}, h("tr", {},
      h("th", { class: "sticky" }, "Mastered"),
      data.units.map((u) => h("td", { class: "mastery-foot" }, `${u.counts.mastered}/${n}`)),
      h("td", {}))));

  return h("div", {}, head, classTabs(classes, section.id, "mastery"),
    hardest.length ? h("section", { class: "card notice bad" }, h("h2", {}, "Needs a re-teach"),
      h("ul", {}, hardest.map((x) => h("li", {}, h("strong", {}, `Unit ${x.u.number}: ${x.u.title}`), " — ",
        `${x.behind} of ${x.worked} students who worked on it are struggling. `,
        h("button", { class: "link no-print", onclick: () => pickUnit(x.i) }, "Choose them"))))) : null,
    h("div", { class: "mastery-legend" }, LEVELS.map(([id, label, , hint]) =>
      h("span", { title: hint }, h("i", { class: `mastery-cell ${id}` }, LEVEL[id].mark), label))),
    bar,
    h("section", { class: "card flush" }, h("div", { class: "scroll-x" }, table)),
    h("p", { class: "muted small" }, "Each cell pools the student's best quiz, textbook exercises and contest answers in the unit. Point at a cell for the numbers; open a name for the student's report."),
    h("p", { class: "muted small no-print" }, "To set practice: tick students, or press a unit (U1, U2 …) to choose everyone struggling with it. Only the chosen students see the work, and it does not count for marks."));
}

async function assignPractice(section, data, studentIds, unit) {
  const [{ units: bank }, year] = await Promise.all([api("/school/question-bank/units"), currentYear()]);
  const ready = new Set(bank.filter((u) => u.ready).map((u) => u.id));
  const unitSel = select("unit_id", data.units.map((u) => [u.id, `Unit ${u.number}: ${u.title}`]), unit?.id || data.units[0].id);
  const kindSel = h("select", { name: "kind" });
  const sectionSel = h("select", { name: "section_id" });
  const sectionField = field("Section to read", sectionSel);
  const units = await api(`/school/classes/${section.id}/units`);
  const fill = () => {
    const quiz = ready.has(unitSel.value);
    kindSel.replaceChildren(
      h("option", { value: "quiz", disabled: !quiz }, quiz ? "A quiz on the unit" : "A quiz on the unit (needs 3 approved questions)"),
      h("option", { value: "section" }, "Read a section again"));
    kindSel.value = quiz ? "quiz" : "section";
    const u = units.units.find((x) => x.id === unitSel.value);
    sectionSel.replaceChildren(...(u?.sections || []).map((s) => h("option", { value: s.id }, `${s.number} ${s.title}`)));
    sectionField.hidden = kindSel.value !== "section";
  };
  unitSel.addEventListener("change", fill);
  kindSel.addEventListener("change", () => { sectionField.hidden = kindSel.value !== "section"; });
  fill();
  formDialog(`Practice for ${studentIds.length} student${studentIds.length === 1 ? "" : "s"}`, [
    field("Unit", unitSel),
    field("Work", kindSel),
    sectionField,
    field("Title (optional)", input("title", { maxlength: 160, placeholder: "e.g. Extra practice: Sets" })),
    field("Due (optional)", ecDateInput("due_on", "", { year: year?.ec_year })),
  ], async (d) => {
    const body = { kind: d.kind, unit_id: d.unit_id, student_ids: studentIds, title: d.title || "",
      section_id: d.kind === "section" ? d.section_id : null, due_on: d.due_on || null };
    await api(`/school/classes/${section.id}/assignments`, { method: "POST", body });
    toast(`Practice set for ${studentIds.length} student${studentIds.length === 1 ? "" : "s"}. Only they see it.`);
  }, "Set practice");
}
