// Printable worksheets: textbook exercises, approved questions of a unit, or a mock exam over a
// whole grade. The answer key prints on its own page, so it can be kept back.

import { api, session } from "../api.js";
import { busy, empty, field, h, input, pageHead, select, toast } from "../ui.js";
import { exercisePicker } from "./learning.js";
import { printPages } from "./shared.js";

const LETTERS = "abcdef";
const SOURCES = [
  ["exercises", "Textbook exercises", "Choose exercises from a section of the textbook."],
  ["bank", "Questions of a unit", "Multiple-choice questions approved in the question bank."],
  ["mock", "Mock exam", "Approved questions from every unit of a grade, like the national exam."],
];
const tidy = (text) => String(text || "").trim().split(/\s+/).join(" ");
const shuffle = (list) => list.map((x) => [Math.random(), x]).sort((a, b) => a[0] - b[0]).map(([, x]) => x);

export async function renderWorksheets(unitId, sectionId) {
  const { units } = await api("/school/question-bank/units");
  const head = pageHead("Worksheets", "Print practice for the class, with the answer key on a separate page.");
  if (!units.length) return h("div", {}, head, empty("No textbook units are loaded on this computer."));
  const grades = [...new Set(units.map((u) => u.grade))];

  let source = "exercises";
  const title = input("title", { maxlength: 120, placeholder: "e.g. Homework, week 3" });
  const forClass = input("class_label", { maxlength: 20, placeholder: "e.g. 8A (optional)" });
  const unitSel = select("unit_id", units.map((u) => [u.id, `Grade ${u.grade} · ${u.label}`]), units.some((u) => u.id === unitId) ? unitId : units[0].id);
  const sectionSel = h("select", { name: "section_id" });
  const gradeSel = select("grade", grades.map((g) => [g, `Grade ${g}`]), grades.includes("8") ? "8" : grades[0]);
  const countSel = select("count", [5, 10, 20, 30, 40].map((n) => [n, `${n} questions`]), 10);
  const perUnitSel = select("per_unit", [2, 3, 5, 8].map((n) => [n, `Up to ${n} per unit`]), 5);
  const keyBox = h("input", { type: "checkbox", name: "key", checked: true });
  const note = h("p", { class: "muted small", role: "status" });
  const picker = exercisePicker();
  let unitData = null;

  const loadUnit = async () => {
    unitData = await api(`/school/question-bank/units/${encodeURIComponent(unitSel.value)}/questions?status=approved`);
    sectionSel.replaceChildren(...unitData.unit.sections.map((s) => h("option", { value: s.id, selected: s.id === sectionId }, `${s.number} ${s.title}`)));
    refresh();
  };
  const refresh = () => {
    const show = (node, on) => { node.closest(".field").hidden = !on; };
    show(unitSel, source !== "mock"); show(sectionSel, source === "exercises");
    show(gradeSel, source === "mock"); show(perUnitSel, source === "mock"); show(countSel, source === "bank");
    picker.node.hidden = source !== "exercises";
    if (source === "exercises" && sectionSel.value) picker.load(sectionSel.value);
    if (source === "bank") note.textContent = `${unitData?.questions.length || 0} approved questions in this unit.`;
    else if (source === "mock") {
      const ready = units.filter((u) => u.grade === gradeSel.value && u.counts.approved);
      note.textContent = `${ready.length} units of grade ${gradeSel.value} have approved questions (${ready.reduce((n, u) => n + u.counts.approved, 0)} in all).`;
    } else note.textContent = "";
  };
  unitSel.addEventListener("change", () => busy(null, loadUnit));
  sectionSel.addEventListener("change", refresh);
  gradeSel.addEventListener("change", refresh);

  const kinds = h("div", { class: "pills", role: "radiogroup", "aria-label": "Worksheet from" }, SOURCES.map(([v, l, hint], i) =>
    h("label", { class: "pill", title: hint }, h("input", { type: "radio", name: "source", value: v, checked: i === 0,
      onchange: () => { source = v; refresh(); } }), h("span", {}, l))));

  const printBtn = h("button", { class: "btn primary", type: "submit" }, "Print");
  const form = h("form", { class: "card wide", onsubmit: (e) => {
    e.preventDefault();
    busy(printBtn, async () => {
      const sheet = await build();
      if (!sheet.items.length) { toast(source === "exercises" ? "Choose at least one exercise" : "There are no approved questions to print", "bad"); return; }
      printPages(worksheet(sheet, keyBox.checked));
    });
  } },
  kinds,
  h("div", { class: "grid2" }, field("Unit", unitSel), field("Section", sectionSel), field("Grade", gradeSel),
    field("How many", countSel), field("Questions per unit", perUnitSel),
    field("Title", title), field("Class", forClass)),
  note, picker.node,
  h("label", { class: "check" }, keyBox, h("span", {}, "Answer key on a separate page",
    h("small", { class: "muted" }, "Textbook exercises show the teacher's answer where one has been set."))),
  h("div", { class: "actions" }, printBtn));

  /** The questions to print, as { heading, subtitle, items: [{ text, context, options, answer }] }. */
  async function build() {
    const common = { title: title.value.trim(), classLabel: forClass.value.trim() };
    if (source === "exercises") {
      const chosen = picker.chosen();
      const keys = await api(`/teacher/answer-keys/${encodeURIComponent(unitSel.value)}`).then((r) => r.keys).catch(() => []);
      const answerOf = (q) => {
        const k = keys.find((key) => tidy(key.question) === tidy(q.question));
        if (!k) return "";
        return k.answer || (k.answer_index !== null && k.answer_index !== undefined ? k.options[k.answer_index] : "");
      };
      const section = unitData.unit.sections.find((s) => s.id === sectionSel.value);
      return { ...common, heading: common.title || `Exercises: ${section.number} ${section.title}`, subtitle: unitData.unit.label,
        items: chosen.map((q) => ({ text: q.question, label: q.label, context: q.context, options: q.type === "choice" ? q.options : [], answer: answerOf(q), page: q.page })) };
    }
    if (source === "bank") {
      const qs = shuffle(unitData.questions).slice(0, Number(countSel.value));
      return { ...common, heading: common.title || `Practice: ${unitData.unit.label}`, subtitle: `Grade ${unitData.unit.grade}`, items: qs.map(bankItem) };
    }
    const ready = units.filter((u) => u.grade === gradeSel.value && u.counts.approved);
    const per = Number(perUnitSel.value);
    const lists = await Promise.all(ready.map((u) => api(`/school/question-bank/units/${encodeURIComponent(u.id)}/questions?status=approved`)));
    const items = lists.flatMap((l) => shuffle(l.questions).slice(0, per).map((q) => ({ ...bankItem(q), unit: `Unit ${l.unit.number}` })));
    return { ...common, heading: common.title || `Grade ${gradeSel.value} mathematics: mock exam`, subtitle: `${items.length} questions · ${ready.length} ${ready.length === 1 ? "unit" : "units"}`, items, mock: true };
  }

  await loadUnit();
  return h("div", {}, head, form);
}

function bankItem(q) {
  const order = shuffle([0, 1, 2, 3]);    // a fresh order each print, so copies differ from the screen
  return { text: q.question, options: order.map((i) => q.options[i]), answer: LETTERS[order.indexOf(q.answer_index)], explanation: q.explanation };
}

function worksheet(sheet, withKey) {
  const school = session.school || {};
  const head = h("header", { class: "ws-head" },
    h("p", { class: "ws-school" }, school.name_en || "", school.name_am ? ` · ${school.name_am}` : ""),
    h("h1", {}, sheet.heading), sheet.subtitle ? h("p", { class: "ws-sub" }, sheet.subtitle) : null,
    h("div", { class: "ws-lines" }, h("span", {}, "Name ________________________"),
      h("span", {}, `Class ${sheet.classLabel || "________"}`), h("span", {}, "Date ____________")));
  let context = "";
  // Textbook exercises keep the book's own labels (2, 3, a, b ...), so the list does not number them again.
  const labelled = sheet.items.some((q) => q.label);
  const items = h("ol", { class: `ws-items${labelled ? " labelled" : ""}` }, sheet.items.map((q) => {
    const intro = q.context && q.context !== context ? h("p", { class: "ws-context" }, q.context) : null;
    context = q.context || "";
    return h("li", {}, intro,
      h("p", {}, q.label ? h("span", { class: "ws-label" }, `${q.label} `) : null, q.text, q.unit ? h("small", {}, ` (${q.unit})`) : null),
      q.options.length
        ? h("ol", { class: "ws-options" }, q.options.map((o, i) => h("li", {}, `${LETTERS[i]}) ${o}`)))
        : h("div", { class: "ws-answer-space" }));
  }));
  const key = withKey ? h("section", { class: "ws-key" },
    h("h2", {}, `Answer key · ${sheet.heading}`),
    h("ol", { class: labelled ? "labelled" : "" }, sheet.items.map((q) => h("li", {}, labelled ? h("span", { class: "ws-label" }, `${q.label || ""} `) : null, q.answer ? h("strong", {}, q.answer) : h("span", { class: "ws-blank" }, "(no answer set)"),
      q.explanation ? h("span", {}, ` · ${q.explanation}`) : null)))) : null;
  return h("div", { class: "print-pages worksheet" }, h("article", {}, head, items), key);
}
