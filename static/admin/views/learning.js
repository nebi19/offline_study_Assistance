import { api, can, session } from "../api.js";
import { busy, ecDateInput, ecLabel, empty, field, formData, formDialog, h, input, pageHead, select, toast } from "../ui.js";
import { currentYear, myClasses, recall, remember, workMark } from "./shared.js";

const KIND = { section: ["", "Read"], quiz: ["accent-chip", "Quiz"], exercises: ["accent-chip", "Exercises"] };
const MIN_READY = 3, MAX_EXERCISES = 40; // match the server

export async function renderLearning(classId) {
  const classes = await myClasses({ groups: true });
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
  const sameGrade = classes.filter((c) => c.grade === section.grade);
  const today = new Date().toLocaleDateString("en-CA");         // YYYY-MM-DD on this computer
  const waiting = (a) => a.opens_on && a.opens_on.gregorian > today;

  const tabs = h("nav", { class: "class-tabs", "aria-label": "Classes" }, h("span", { class: "tabs-label" }, "Class"), classes.map((c) =>
    h("a", { href: `#/learning/${c.id}`, class: c.id === classId ? "active" : "", "aria-current": c.id === classId ? "page" : null }, c.label)));

  // Setting work is the main job here: its own card, opened from the button at the top.
  const setWork = manage && units.length ? h("details", { class: "card set-work", id: "set-work", open: !assignments.length },
    h("summary", {}, h("span", { class: "plus", "aria-hidden": "true" }, "+"), h("span", {}, "Set new work"),
      h("small", { class: "muted" }, "Reading, exercises or a practice quiz")),
    assignmentForm(classId, units, year, refresh, bank, sameGrade.filter((c) => c.id !== classId))) : null;

  // ------------------------------------------------------------- assignments
  const work = h("section", { class: "card" }, h("h2", {}, "Work set for the class"),
    assignments.length ? h("ul", { class: "work-list" }, assignments.map((a) => h("li", {},
      h("span", { class: `chip ${KIND[a.kind][0]}` }, KIND[a.kind][1]),
      h("div", { class: "grow" }, h("strong", {}, a.title), waiting(a) ? h("span", { class: "chip" }, "From ", ecLabel(a.opens_on)) : null,
        h("small", { class: "muted" }, a.unit?.label || "", a.due_on ? ` · due ${ecLabel(a.due_on)}` : "", a.exercise_count ? ` · ${a.exercise_count} exercises` : "", a.note ? ` · ${a.note}` : ""),
        a.kind === "quiz" && bank.some((b) => b.id === a.unit?.id && !b.ready)
          ? h("small", { class: "bad-text" }, "Students cannot open this quiz: approve more questions in the ", h("a", { class: "link", href: `#/bank/${encodeURIComponent(a.unit.id)}` }, "question bank")) : null),
      h("div", { class: "work-actions" },
        a.kind !== "section" && signedIn && can("insights.view") ? h("a", { class: "btn small-btn", href: `#/answers/${a.id}` }, "See answers") : null,
        manage ? h("button", { class: "link", onclick: () => editWork(a, year, refresh) }, "Edit") : null,
        manage ? h("button", { class: "link", onclick: () => setAgain(a, sameGrade, classId, year, refresh) }, "Set again") : null,
        manage ? h("button", { class: "link", onclick: (e) => busy(e.target, async () => {
          await api(`/school/assignments/${a.id}/archive`, { method: "POST" });
          toast("Removed from the students' list");
          await refresh();
        }) }, "Done with it") : null))))
      : h("p", { class: "muted" }, "Nothing set yet. Students see new work at the top of their page."),
    manage ? earlierWork(classId, sameGrade, year, refresh) : null);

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
          h("thead", {}, h("tr", {}, h("th", {}, "Student"), progress.assignments.map((a) => h("th", { title: a.student_ids?.length ? `${a.title} (for ${a.student_ids.length} students)` : a.title },
            short(a.title), a.student_ids?.length ? h("small", { class: "muted" }, ` · ${a.student_ids.length}`) : null)))),
          h("tbody", {}, progress.students.map((s) => h("tr", {},
            h("td", {}, `${s.roster_no}. ${s.full_name}`),
            progress.assignments.map((a) => {
              const st = s.work[a.id];
              if (!st) return h("td", { class: "cell-none", title: "Not set for this student" }, "");   // practice for others
              return h("td", { class: st.done ? "cell-done" : "cell-open" },
                workMark(st, a));
            })))))))
    : null;

  const activityBox = activity ? h("section", { class: "card" }, h("h2", {}, "Class activity by unit"),
    h("table", { class: "table compact" },
      h("thead", {}, h("tr", {}, ["Unit", "Questions asked", "Not in the book", "Quizzes", "Average", "Exercises checked"].map((t) => h("th", {}, t)))),
      h("tbody", {}, activity.units.map((u) => h("tr", {},
        h("td", {}, u.label), h("td", { class: "num" }, u.questions), h("td", { class: "num" }, u.unanswered),
        h("td", { class: "num" }, u.quiz_attempts), h("td", { class: "num" }, u.quiz_average == null ? "–" : `${Math.round(u.quiz_average)}%`),
        h("td", { class: "num" }, u.exercises_checked ? `${u.exercises_correct}/${u.exercises_checked} right` : "–")))))) : null;

  box.append(pageHead(["Class work", " · ", section.label], signedIn ? "Set work, choose units, and see each student's progress."
    : "Set work and choose units. Turn on PIN sign-in in School settings to see each student's progress."),
  tabs, setWork, work, progressBox, activityBox, unitList);
  return box;
}

/** Work that is done with, fetched when opened: put it back, or set it again. */
function earlierWork(classId, classes, year, refresh) {
  const list = h("div", {});
  const box = h("details", { class: "earlier-work" }, h("summary", {}, "Earlier work"), list);
  box.addEventListener("toggle", async () => {
    if (!box.open || list.childElementCount) return;
    list.replaceChildren(h("p", { class: "muted" }, "Loading…"));
    const old = await api(`/school/classes/${classId}/assignments?include_archived=true`).then((r) => r.assignments.filter((a) => a.archived))
      .catch((err) => { toast(err.message, "bad"); box.open = false; return null; });
    if (!old) { list.replaceChildren(); return; }
    list.replaceChildren(old.length ? h("ul", { class: "work-list" }, old.map((a) => h("li", {},
      h("span", { class: `chip ${KIND[a.kind][0]}` }, KIND[a.kind][1]),
      h("div", { class: "grow" }, h("strong", {}, a.title), h("small", { class: "muted" }, a.unit?.label || "")),
      h("div", { class: "work-actions" },
        a.kind !== "section" && can("insights.view") && session.school?.settings?.student_mode === "signed_in"
          ? h("a", { class: "btn small-btn", href: `#/answers/${a.id}` }, "See answers") : null,
        h("button", { class: "link", onclick: () => setAgain(a, classes, classId, year, refresh) }, "Set again"),
        h("button", { class: "link", onclick: (e) => busy(e.target, async () => {
          await api(`/school/assignments/${a.id}/reopen`, { method: "POST" });
          toast("Back on the students' list");
          await refresh();
        }) }, "Put it back")))))
      : h("p", { class: "muted" }, "Work you are done with is kept here."));
  });
  return box;
}

function editWork(a, year, refresh) {
  const day = (d) => d?.ec || "";
  formDialog("Edit the work", [
    field("Title", input("title", { maxlength: 160, minlength: 2, required: true, value: a.title })),
    field("Note for students", input("note", { maxlength: 1000, value: a.note })),
    field("Students see it from (optional)", ecDateInput("opens_on", day(a.opens_on), { year: year?.ec_year })),
    field("Due (optional)", ecDateInput("due_on", day(a.due_on), { year: year?.ec_year })),
    h("p", { class: "muted small" }, "The unit and the questions stay as they are, so nobody loses what they did."),
  ], async (d) => {
    await api(`/school/assignments/${a.id}`, { method: "PATCH", body: { title: d.title, note: d.note, due_on: d.due_on || null, opens_on: d.opens_on || null } });
    toast("Saved");
    await refresh();
  });
}

/** The same work once more, for this class or others of the grade. */
function setAgain(a, classes, classId, year, refresh) {
  formDialog("Set it again", [
    h("p", {}, h("strong", {}, a.title)),
    classChecks("class_ids", "Classes", classes, [classId]),
    field("Students see it from (optional)", ecDateInput("opens_on", "", { year: year?.ec_year })),
    field("Due (optional)", ecDateInput("due_on", "", { year: year?.ec_year })),
    a.student_ids.length ? h("p", { class: "muted small" }, "This was practice for some students. Set again, it is for the whole class.") : null,
  ], async (d) => {
    if (!d.class_ids?.length) throw new Error("Choose at least one class");
    await api(`/school/assignments/${a.id}/copy`, { method: "POST", body: { class_ids: d.class_ids, due_on: d.due_on || null, opens_on: d.opens_on || null } });
    toast("Work set. Students see it on their page.");
    await refresh();
  }, "Set work");
}

const classChecks = (name, legend, classes, chosen = []) => h("fieldset", { class: "class-checks" }, h("legend", {}, legend),
  classes.map((c) => h("label", { class: "check" },
    h("input", { type: "checkbox", name, dataset: { multi: "1" }, value: c.id, checked: chosen.includes(c.id) }), h("span", {}, c.label))));

function assignmentForm(classId, units, year, refresh, bank = [], others = []) {
  const unitSel = select("unit_id", units.map((u) => [u.id, u.label]), units.find((u) => !u.hidden)?.id || units[0].id);
  const sectionSel = select("section_id", [], "");
  const fillSections = () => {
    const unit = units.find((u) => u.id === unitSel.value);
    sectionSel.replaceChildren(...unit.sections.map((s) => h("option", { value: s.id }, `${s.number} ${s.title}`)));
  };
  // A quiz set as work uses only approved questions.
  const quizHint = h("p", { class: "muted small", hidden: true });
  const fillHint = () => {
    const b = bank.find((u) => u.id === unitSel.value);
    quizHint.replaceChildren(b?.ready
      ? `Instant quiz from ${b.counts.approved} approved questions.`
      : `This unit has ${b?.counts.approved || 0} of the ${MIN_READY} approved questions a quiz needs. `,
    b?.ready ? "" : h("a", { class: "link", href: `#/bank/${encodeURIComponent(unitSel.value)}` }, "Open the question bank"));
    submit.disabled = kindNow === "quiz" && !b?.ready;
  };
  let kindNow = "section";
  const submit = h("button", { class: "btn primary", type: "submit" }, "Set work");
  const picker = exercisePicker();
  const showPicker = () => { picker.node.hidden = kindNow !== "exercises"; if (kindNow === "exercises") picker.load(sectionSel.value); };
  unitSel.addEventListener("change", () => { fillSections(); fillHint(); showPicker(); });
  sectionSel.addEventListener("change", showPicker);
  fillSections();
  fillHint();
  const sectionField = field("Section", sectionSel);
  const kind = h("div", { class: "pills", role: "radiogroup" },
    [["section", "Read a section"], ["exercises", "Exercises"], ["quiz", "Practice quiz"]].map(([v, l], i) =>
      h("label", { class: "pill" }, h("input", { type: "radio", name: "kind", value: v, checked: i === 0,
        onchange: () => { kindNow = v; sectionField.hidden = v === "quiz"; sectionSel.disabled = v === "quiz"; quizHint.hidden = v !== "quiz"; fillHint(); showPicker(); } }), h("span", {}, l))));

  const form = h("form", { class: "assign-form", onsubmit: (e) => {
    e.preventDefault();
    const d = formData(form);
    const exercises = d.kind === "exercises" ? picker.chosen() : [];
    if (d.kind === "exercises" && !exercises.length) { toast("Choose at least one exercise", "bad"); return; }
    if (exercises.length > MAX_EXERCISES) { toast(`Choose at most ${MAX_EXERCISES} exercises`, "bad"); return; }
    busy(form.querySelector("button[type=submit]"), async () => {
      await api(`/school/classes/${classId}/assignments`, { method: "POST", body: {
        kind: d.kind, unit_id: d.unit_id, section_id: d.kind === "quiz" ? null : d.section_id, exercises,
        title: d.title, note: d.note, due_on: d.due_on || null, opens_on: d.opens_on || null, also_class_ids: d.also || [] } });
      toast("Work set. Students see it on their page.");
      await refresh();
    });
  } },
  kind,
  quizHint,
  h("div", { class: "grid2" }, field("Unit", unitSel), sectionField,
    field("Title", input("title", { maxlength: 160, placeholder: "Leave empty for an automatic title" })),
    field("Due (optional)", ecDateInput("due_on", "", { year: year?.ec_year })),
    field("Students see it from (optional)", ecDateInput("opens_on", "", { year: year?.ec_year }))),
  others.length ? classChecks("also", "Also for", others) : null,
  picker.node,
  field("Note for students", input("note", { maxlength: 1000, placeholder: "e.g. Try exercises 1–5" })),
  h("div", { class: "actions" }, submit));
  return form;
}

/** Tick the textbook exercises of a section that the app can check. */
export function exercisePicker() {
  const node = h("div", { class: "exercise-picker", hidden: true });
  let items = [], loaded = null;
  const count = h("p", { class: "muted small", role: "status" });
  const boxes = () => [...node.querySelectorAll("input[data-exercise]")];
  const recount = () => { count.textContent = `${boxes().filter((b) => b.checked).length} of ${items.length} chosen`; };
  const load = async (sectionId) => {
    if (loaded === sectionId) return;
    loaded = sectionId;
    items = [];
    node.replaceChildren(h("p", { class: "muted" }, "Loading…"));
    try {
      const section = await api(`/sections/${encodeURIComponent(sectionId)}`);
      if (loaded !== sectionId) return; // another section was chosen meanwhile
      items = window.sectionExercises(section.pages);
    } catch (err) {
      loaded = null;
      node.replaceChildren(h("p", { class: "error" }, err.message));
      return;
    }
    if (!items.length) { node.replaceChildren(h("p", { class: "muted" }, "This section has no exercises the app can check. Choose another section, or set it to read.")); return; }
    const groups = [...new Set(items.map((e) => e.group))];
    node.replaceChildren(h("p", { class: "muted small" }, "Read them before you choose: a few come out of the book scrambled. Exercises that need a picture are left out."), count, ...groups.map((g) => {
      const all = h("input", { type: "checkbox", onchange: () => { set.querySelectorAll("input[data-exercise]").forEach((b) => { b.checked = all.checked; }); recount(); } });
      let context = "";
      const set = h("fieldset", {}, h("legend", {}, h("label", { class: "check" }, all, h("span", {}, g))),
        items.map((e, i) => {
          if (e.group !== g) return null;
          const intro = e.context && e.context !== context ? h("p", { class: "muted small" }, e.context) : null;
          context = e.context;
          return [intro, h("label", { class: "check" }, h("input", { type: "checkbox", dataset: { exercise: i }, onchange: recount }),
            h("span", {}, h("strong", {}, e.label), ` ${e.question}`))];
        }));
      return set;
    }));
    recount();
  };
  return { node, load, chosen: () => boxes().filter((b) => b.checked).map((b) => items[Number(b.dataset.exercise)]) };
}

const short = (t) => (t.length > 18 ? `${t.slice(0, 17)}…` : t);
