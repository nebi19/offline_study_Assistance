import { api, can, session } from "../api.js";
import { busy, ecDateInput, ecLabel, empty, field, formData, h, input, pageHead, select, toast } from "../ui.js";
import { currentYear, myClasses, recall, remember } from "./shared.js";

export async function renderLearning(classId) {
  const classes = await myClasses();
  if (!classes.length) return h("div", {}, pageHead("Class work"), empty("There are no classes for you yet."));
  classId = classes.some((c) => c.id === classId) ? classId : (classes.find((c) => c.id === recall("classId"))?.id || classes[0].id);
  remember("classId", classId);
  const manage = can("units.manage");
  const signedIn = session.school?.settings?.student_mode === "signed_in";
  const [{ class: section, units }, { assignments }, activity, progress, year] = await Promise.all([
    api(`/school/classes/${classId}/units`),
    api(`/school/classes/${classId}/assignments`),
    can("insights.view") ? api(`/school/classes/${classId}/activity`) : null,
    can("insights.view") && signedIn ? api(`/school/classes/${classId}/progress`) : null,
    currentYear(),
  ]);
  const bank = manage ? await api("/school/question-bank/units").then((r) => r.units).catch(() => []) : [];
  const box = h("div", {});
  const refresh = async () => box.replaceWith(await renderLearning(classId));

  const tabs = h("nav", { class: "class-tabs", "aria-label": "Classes" }, classes.map((c) =>
    h("a", { href: `#/learning/${c.id}`, class: c.id === classId ? "active" : "" }, c.label)));

  // ------------------------------------------------------------- assignments
  const work = h("section", { class: "card" }, h("h2", {}, "Work set for the class"),
    assignments.length ? h("ul", { class: "work-list" }, assignments.map((a) => h("li", {},
      h("span", { class: `chip ${a.kind === "quiz" ? "accent-chip" : ""}` }, a.kind === "quiz" ? "Quiz" : "Read"),
      h("div", { class: "grow" }, h("strong", {}, a.title),
        h("small", { class: "muted" }, a.unit?.label || "", a.due_on ? ` · due ${ecLabel(a.due_on)}` : "", a.note ? ` · ${a.note}` : "")),
      manage ? h("button", { class: "link", onclick: (e) => busy(e.target, async () => {
        await api(`/school/assignments/${a.id}/archive`, { method: "POST" });
        toast("Removed from the students' list");
        await refresh();
      }) }, "Done with it") : null)))
      : h("p", { class: "muted" }, "Nothing set yet. Students see new work at the top of their page."),
    manage && units.length ? assignmentForm(classId, units, year, refresh, bank) : null);

  // ------------------------------------------------------------------- units
  const unitList = h("section", { class: "card" }, h("h2", {}, `Units students of ${section.label} can open`),
    h("p", { class: "muted small" }, "Units of other grades follow the school-wide setting, so students can revise."),
    units.length ? h("table", { class: "table" }, h("tbody", {}, units.map((u) => h("tr", {},
      h("td", {}, h("strong", {}, u.label)),
      h("td", {}, u.hidden ? h("span", { class: "chip" }, "Hidden") : h("span", { class: "chip good" }, "Open"),
        u.hidden_school_wide ? h("small", { class: "muted" }, " hidden school-wide") : null),
      h("td", { class: "right" }, manage ? select("", [["", "Follow the school"], ["shown", "Open"], ["hidden", "Hidden"]],
        u.class_choice || "", { "aria-label": `Visibility of ${u.label}`, onchange: (e) => busy(e.target, async () => {
          const v = e.target.value;
          await api(`/school/classes/${classId}/units/${encodeURIComponent(u.id)}`, { method: "PUT", body: { hidden: v === "" ? null : v === "hidden" } });
          await refresh();
        }) }) : null)))))
      : h("p", { class: "muted" }, `No textbook units for grade ${section.grade} are loaded on this computer.`));

  // ---------------------------------------------------------------- progress
  const progressBox = progress && progress.assignments.length && progress.students.length
    ? h("section", { class: "card" }, h("h2", {}, "Who has done the work"),
        h("div", { class: "scroll" }, h("table", { class: "table compact matrix" },
          h("thead", {}, h("tr", {}, h("th", {}, "Student"), progress.assignments.map((a) => h("th", { title: a.title }, short(a.title))))),
          h("tbody", {}, progress.students.map((s) => h("tr", {},
            h("td", {}, `${s.roster_no}. ${s.full_name}`),
            progress.assignments.map((a) => {
              const st = s.work[a.id];
              return h("td", { class: st.done ? "cell-done" : "cell-open" },
                st.done ? (st.total ? `${st.best_score}/${st.total}` : "✓") : "–");
            })))))))
    : null;

  const activityBox = activity ? h("section", { class: "card" }, h("h2", {}, "Class activity by unit"),
    h("table", { class: "table compact" },
      h("thead", {}, h("tr", {}, ["Unit", "Questions asked", "Not in the book", "Quizzes", "Average", "Exercises checked"].map((t) => h("th", {}, t)))),
      h("tbody", {}, activity.units.map((u) => h("tr", {},
        h("td", {}, u.label), h("td", { class: "num" }, u.questions), h("td", { class: "num" }, u.unanswered),
        h("td", { class: "num" }, u.quiz_attempts), h("td", { class: "num" }, u.quiz_average == null ? "–" : `${Math.round(u.quiz_average)}%`),
        h("td", { class: "num" }, u.exercises_checked ? `${u.exercises_correct}/${u.exercises_checked} right` : "–")))))) : null;

  box.append(pageHead("Class work", signedIn ? "Set work, choose units, and see each student's progress."
    : "Set work and choose units. Turn on PIN sign-in in School settings to see each student's progress."),
  tabs, work, progressBox, activityBox, unitList);
  return box;
}

function assignmentForm(classId, units, year, refresh, bank = []) {
  const unitSel = select("unit_id", units.map((u) => [u.id, u.label]), units.find((u) => !u.hidden)?.id || units[0].id);
  const sectionSel = select("section_id", [], "");
  const fillSections = () => {
    const unit = units.find((u) => u.id === unitSel.value);
    sectionSel.replaceChildren(...unit.sections.map((s) => h("option", { value: s.id }, `${s.number} ${s.title}`)));
  };
  // For quizzes: say whether students get one at once (approved bank questions) or wait for the AI.
  const quizHint = h("p", { class: "muted small", hidden: true });
  const fillHint = () => {
    const b = bank.find((u) => u.id === unitSel.value);
    quizHint.replaceChildren(b?.ready
      ? `Instant quiz: ${b.counts.approved} approved questions in the question bank.`
      : "No approved bank questions yet: the AI writes each quiz when a student opens it (a few minutes). ",
    b?.ready ? "" : h("a", { href: `#/bank/${encodeURIComponent(unitSel.value)}` }, "Open the question bank"));
  };
  unitSel.addEventListener("change", () => { fillSections(); fillHint(); });
  fillSections();
  fillHint();
  const sectionField = field("Section", sectionSel);
  const kind = h("div", { class: "pills", role: "radiogroup" },
    [["section", "Read a section"], ["quiz", "Practice quiz"]].map(([v, l], i) =>
      h("label", { class: "pill" }, h("input", { type: "radio", name: "kind", value: v, checked: i === 0,
        onchange: () => { sectionField.hidden = v !== "section"; sectionSel.disabled = v !== "section"; quizHint.hidden = v !== "quiz"; } }), h("span", {}, l))));

  const form = h("form", { class: "assign-form", onsubmit: (e) => {
    e.preventDefault();
    const d = formData(form);
    busy(form.querySelector("button[type=submit]"), async () => {
      await api(`/school/classes/${classId}/assignments`, { method: "POST", body: {
        kind: d.kind, unit_id: d.unit_id, section_id: d.kind === "section" ? d.section_id : null,
        title: d.title, note: d.note, due_on: d.due_on || null } });
      toast("Work set. Students see it on their page.");
      await refresh();
    });
  } },
  h("h3", {}, "Set new work"),
  kind,
  quizHint,
  h("div", { class: "grid2" }, field("Unit", unitSel), sectionField,
    field("Title", input("title", { maxlength: 160, placeholder: "Leave empty for an automatic title" })),
    field("Due (optional)", ecDateInput("due_on", "", { year: year?.ec_year }))),
  field("Note for students", input("note", { maxlength: 1000, placeholder: "e.g. Try exercises 1–5" })),
  h("div", { class: "actions" }, h("button", { class: "btn primary", type: "submit" }, "Set work")));
  return form;
}

const short = (t) => (t.length > 18 ? `${t.slice(0, 17)}…` : t);
