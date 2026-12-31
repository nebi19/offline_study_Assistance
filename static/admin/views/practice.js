// "Set practice": one dialog, opened from every page that shows who or what needs work.

import { api } from "../api.js";
import { busy, ecDateInput, field, formDialog, h, input, select, toast } from "../ui.js";
import { language } from "../i18n.js";
import { exercisePicker } from "./learning.js";
import { currentYear } from "./shared.js";

const MAX_EXERCISES = 40; // match the server
const inAmharic = () => language() === "am";

/** Practice for some students (their ids) or, without ``students``, for the whole class.
 *  ``unitId`` and ``sectionId`` say what it should be about; the teacher can still change them. */
export async function setPractice({ classId, students = [], unitId = "", sectionId = "" }) {
  const [{ class: section, units }, bank, year] = await Promise.all([
    api(`/school/classes/${classId}/units`),
    api("/school/question-bank/units").then((r) => r.units).catch(() => []),
    currentYear(),
  ]);
  const start = units.find((u) => u.id === unitId) || (unitId ? null : units.find((u) => !u.hidden) || units[0]);
  if (!start) {
    toast(units.length ? "This unit belongs to another grade, so it cannot be set for this class." : "This class has no units to show.", "bad");
    return;
  }
  const ready = new Set(bank.filter((u) => u.ready).map((u) => u.id));
  const picker = exercisePicker();
  const unitSel = select("unit_id", units.map((u) => [u.id, u.label]), start.id);
  const kindSel = h("select", { name: "kind" });
  const sectionSel = h("select", { name: "section_id" });
  const sectionField = field("Section", sectionSel);
  const sync = () => {
    sectionField.hidden = kindSel.value === "quiz";
    picker.node.hidden = kindSel.value !== "exercises";
    if (kindSel.value === "exercises" && sectionSel.value) picker.load(sectionSel.value);
  };
  const fill = (kind = "") => {
    const quiz = ready.has(unitSel.value), sections = units.find((u) => u.id === unitSel.value).sections;
    kindSel.replaceChildren(
      h("option", { value: "quiz", disabled: !quiz }, quiz ? "A quiz on the unit" : "A quiz on the unit (needs 3 approved questions)"),
      h("option", { value: "exercises" }, "Exercises from the book"),
      h("option", { value: "section" }, "Read a section again"));
    kindSel.value = kind || (quiz ? "quiz" : "exercises");
    sectionSel.replaceChildren(...sections.map((s) => h("option", { value: s.id, selected: s.id === sectionId }, `${s.number} ${s.title}`)));
    sync();
  };
  unitSel.addEventListener("change", () => fill());
  kindSel.addEventListener("change", sync);
  sectionSel.addEventListener("change", sync);
  fill(sectionId ? "exercises" : "");

  const n = students.length;
  const heading = n ? (inAmharic() ? `ልምምድ ለ${n} ተማሪዎች` : `Practice for ${n} student${n === 1 ? "" : "s"}`)
    : (inAmharic() ? `ልምምድ ለ${section.label}` : `Practice for ${section.label}`);
  formDialog(heading, [
    field("Unit", unitSel),
    field("Work", kindSel),
    sectionField,
    picker.node,
    field("Title (optional)", input("title", { maxlength: 160, placeholder: "e.g. Extra practice: Sets" })),
    field("Due (optional)", ecDateInput("due_on", "", { year: year?.ec_year })),
  ], async (d) => {
    const exercises = d.kind === "exercises" ? picker.chosen() : [];
    if (d.kind === "exercises" && !exercises.length) throw new Error("Choose at least one exercise");
    if (exercises.length > MAX_EXERCISES) throw new Error(`Choose at most ${MAX_EXERCISES} exercises`);
    await api(`/school/classes/${classId}/assignments`, { method: "POST", body: {
      kind: d.kind, unit_id: d.unit_id, section_id: d.kind === "quiz" ? null : d.section_id, exercises,
      student_ids: students, title: d.title || "", due_on: d.due_on || null } });
    toast(n ? "Practice set. Only the chosen students see it." : "Work set. Students see it on their page.");
  }, "Set practice");
}

/** The button for it. ``about`` is what setPractice takes, or a function that finds it out first. */
export const practiceButton = (about, label = "Set practice", cls = "btn small-btn no-print") =>
  h("button", { class: cls, type: "button", onclick: (e) => busy(e.currentTarget, async () =>
    setPractice(typeof about === "function" ? await about() : about)) }, label);
