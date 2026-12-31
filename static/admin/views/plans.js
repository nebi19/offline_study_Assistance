// Daily lesson plans. The teacher picks a class, a textbook section, the period and the day;
// the AI writes a first draft from that section in the background; the teacher edits and prints it.
// Four stages, as Ethiopian schools use: Introduction, Presentation, Stabilization, Evaluation.

import { api, session } from "../api.js";
import { busy, confirmDialog, ecDateInput, ecLabel, empty, field, h, pageHead, select, toast } from "../ui.js";
import { currentYear, myClasses, printPages, recall, remember } from "./shared.js";

const STAGES = { introduction: "Introduction", presentation: "Presentation", stabilization: "Stabilization", evaluation: "Evaluation" };
const STATE = { writing: "The AI is writing…", ready: "Ready", failed: "Not written" };

export async function renderPlans(id) {
  if (id === "new") return newPlan();
  return id ? planPage(id) : list();
}

// ------------------------------------------------------------------------ list

async function list() {
  const { plans } = await api("/school/lesson-plans");
  const head = pageHead("Lesson plans", "A plan for each lesson, written from the textbook. The AI writes the first draft; you check it, change it and print it.",
    h("a", { class: "btn primary", href: "#/plans/new" }, "New lesson plan"));
  if (!plans.length) {
    return h("div", {}, head, empty("No lesson plans yet. Choose a class and a textbook section, and a first draft is ready in a minute or two.",
      h("a", { class: "btn primary", href: "#/plans/new" }, "New lesson plan")));
  }
  const others = plans.some((p) => p.author.id !== session.me?.id);
  return h("div", {}, head, h("section", { class: "card flush" }, h("table", { class: "table" },
    h("thead", {}, h("tr", {}, h("th", {}, "Day"), h("th", {}, "Lesson"), h("th", {}, "Class"),
      others ? h("th", {}, "Teacher") : null, h("th", {}, ""))),
    h("tbody", {}, plans.map((p) => h("tr", {},
      h("td", {}, p.lesson_on ? ecLabel(p.lesson_on) : "–"),
      h("td", {}, h("a", { class: "link", href: `#/plans/${p.id}` }, p.title),
        h("div", { class: "muted small" }, `Unit ${p.unit.number}: ${p.unit.title}`)),
      h("td", {}, p.class.label),
      others ? h("td", {}, p.author.full_name) : null,
      h("td", {}, h("span", { class: `chip ${p.state === "ready" ? "good" : p.state === "failed" ? "bad" : ""}` }, STATE[p.state]))))))));
}

// --------------------------------------------------------------------- new plan

async function newPlan() {
  const [classes, year] = await Promise.all([myClasses({ groups: true }), currentYear()]);
  const head = pageHead("New lesson plan", "", h("a", { class: "btn", href: "#/plans" }, "Back"));
  if (!classes.length) return h("div", {}, head, empty("There are no classes for you yet."));
  const classSel = select("class_id", classes.map((c) => [c.id, c.label]), classes.find((c) => c.id === recall("classId"))?.id || classes[0].id);
  const unitSel = h("select", { name: "unit" });
  const sectionSel = h("select", { name: "section_id", required: true });
  const minutes = select("period_minutes", [[40, "40 minutes"], [45, "45 minutes"], [50, "50 minutes"], [80, "Double period (80 minutes)"]], 40);
  const day = ecDateInput("lesson_on", "", { year: year?.ec_year });
  const ai = h("input", { type: "checkbox", checked: true });
  let units = [];
  const fillSections = () => {
    const u = units.find((x) => x.id === unitSel.value);
    sectionSel.replaceChildren(...(u?.sections || []).filter((s) => !String(s.number).startsWith("S"))
      .map((s) => h("option", { value: s.id }, `${s.number} ${s.title}`)));
  };
  const fillUnits = async () => {
    remember("classId", classSel.value);
    units = (await api(`/school/classes/${classSel.value}/units`)).units;
    unitSel.replaceChildren(...units.map((u) => h("option", { value: u.id }, `Unit ${u.number}: ${u.title}`)));
    fillSections();
  };
  classSel.addEventListener("change", fillUnits);
  unitSel.addEventListener("change", fillSections);
  await fillUnits();
  const save = h("button", { class: "btn primary big", type: "submit" }, "Make the plan");
  const form = h("form", { class: "card wide", onsubmit: (e) => {
    e.preventDefault();
    busy(save, async () => {
      const plan = await api("/school/lesson-plans", { method: "POST", body: {
        class_id: classSel.value, section_id: sectionSel.value, period_minutes: Number(minutes.value),
        lesson_on: day.querySelector("input[type=hidden]").value || null, use_ai: ai.checked } });
      location.hash = `#/plans/${plan.id}`;
    });
  } },
  h("div", { class: "grid2" }, field("Class", classSel), field("Unit", unitSel)),
  field("Textbook section (the lesson)", sectionSel),
  h("div", { class: "grid2" }, field("Period", minutes), field("Day of the lesson (optional)", day)),
  h("label", { class: "check" }, ai, " ", h("span", {}, h("strong", {}, "Write a first draft with the AI"),
    h("small", { class: "muted" }, "It reads the textbook section and fills in every part. It takes a minute or two; you can do other work meanwhile."))),
  h("div", { class: "actions" }, save));
  return h("div", {}, head, form);
}

// ------------------------------------------------------------------- one plan

async function planPage(id) {
  const root = h("div", {});
  let plan = await api(`/school/lesson-plans/${id}`);
  const draw = () => {
    root.replaceChildren(...(plan.state === "writing" ? writing() : plan.author.id === session.me?.id ? editor() : reader()));
  };
  const reload = async () => { plan = await api(`/school/lesson-plans/${id}`); draw(); };

  // ---- while the AI writes
  let timer = null;
  const writing = () => {
    clearInterval(timer);
    let shown = false;
    timer = setInterval(async () => {
      if (!root.isConnected) { if (shown) clearInterval(timer); return; }
      shown = true;
      try {
        const next = await api(`/school/lesson-plans/${id}`);
        if (next.state !== "writing") { clearInterval(timer); plan = next; draw(); if (next.state === "ready") toast("The first draft is ready. Check it and change what you need."); }
      } catch { /* try again next time */ }
    }, 3000);
    return [pageHead(plan.title, `${plan.class.label} · Unit ${plan.unit.number}: ${plan.unit.title}`, h("a", { class: "btn", href: "#/plans" }, "Back")),
      h("section", { class: "card intro plan-wait" }, h("div", { class: "loader", "aria-hidden": "true" }, h("i"), h("i"), h("i")),
        h("h2", {}, "The AI is writing your plan"),
        h("p", { class: "muted" }, "It reads the textbook section and writes objectives, the four stages, questions and homework. This takes a minute or two on the school computer. You can leave this page; the plan keeps being written.")) ];
  };

  // ---- the author's editor
  const lines = (name, values, rows = 3) => h("textarea", { name, rows, placeholder: "One per line" }, (values || []).join("\n"));
  const editor = () => {
    const title = h("input", { name: "title", value: plan.title, required: true, minlength: 2, maxlength: 160 });
    const minutes = h("input", { name: "period_minutes", type: "number", min: 30, max: 120, value: plan.period_minutes, class: "num" });
    const day = ecDateInput("lesson_on", plan.lesson_on?.ec || "");
    const objectives = lines("objectives", plan.objectives);
    const materials = lines("materials", plan.materials, 2);
    const assessment = lines("assessment", plan.assessment);
    const homework = h("textarea", { name: "homework", rows: 2 }, plan.homework);
    const notes = h("textarea", { name: "notes", rows: 3, placeholder: "After the lesson: what went well, what to change next time" }, plan.notes);
    const total = h("strong", {});
    const stepRows = plan.steps.map((s) => ({
      stage: s.stage,
      minutes: h("input", { type: "number", min: 0, max: 120, value: s.minutes, class: "num", "aria-label": `${STAGES[s.stage]} minutes`, oninput: () => sum() }),
      teacher: h("textarea", { rows: 4, "aria-label": `${STAGES[s.stage]}: teacher's activity` }, s.teacher),
      students: h("textarea", { rows: 4, "aria-label": `${STAGES[s.stage]}: students' activity` }, s.students),
    }));
    const sum = () => {
      const n = stepRows.reduce((a, r) => a + Number(r.minutes.value || 0), 0);
      total.textContent = `${n} of ${minutes.value} minutes`;
      total.className = n === Number(minutes.value) ? "" : "bad-text";
    };
    minutes.addEventListener("input", sum);
    sum();
    const split = (ta) => ta.value.split("\n").map((x) => x.trim()).filter(Boolean);
    const body = () => ({
      title: title.value.trim(), period_minutes: Number(minutes.value), lesson_on: day.querySelector("input[type=hidden]").value || null,
      objectives: split(objectives), materials: split(materials), assessment: split(assessment),
      homework: homework.value, notes: notes.value,
      steps: stepRows.map((r) => ({ stage: r.stage, minutes: Number(r.minutes.value || 0), teacher: r.teacher.value, students: r.students.value })),
    });
    const saveBtn = h("button", { class: "btn primary", type: "submit" }, "Save");
    const save = () => busy(saveBtn, async () => {
      plan = await api(`/school/lesson-plans/${id}`, { method: "PUT", body: body() });
      toast("Saved.");
      draw();
    });
    const failed = plan.state === "failed" ? h("section", { class: "card notice bad" },
      h("h2", {}, "The AI could not write this plan"),
      h("p", {}, plan.message || "Please try again."),
      h("p", { class: "muted small" }, "Try again, or write the plan yourself below and press Save."),
      h("button", { class: "btn", type: "button", onclick: (e) => busy(e.currentTarget, async () => {
        plan = await api(`/school/lesson-plans/${id}/rewrite`, { method: "POST" }); draw();
      }) }, "Try again")) : null;
    return [
      pageHead(plan.title, `${plan.class.label} · Unit ${plan.unit.number}: ${plan.unit.title}${plan.written_by_ai ? " · first draft by the AI" : ""}`,
        h("a", { class: "btn", href: "#/plans" }, "Back"),
        h("button", { class: "btn", onclick: () => printPlan(plan) }, "Print"),
        plan.state === "ready" ? h("button", { class: "btn", onclick: (e) => busy(e.currentTarget, async () => {
          if (!await confirmDialog("Write the plan again with the AI? What is in it now is replaced; your notes after the lesson stay.", "Write again")) return;
          plan = await api(`/school/lesson-plans/${id}/rewrite`, { method: "POST" }); draw();
        }) }, "Write again with the AI") : null,
        h("button", { class: "link danger", onclick: (e) => busy(e.currentTarget, async () => {
          if (!await confirmDialog("Delete this lesson plan?", "Delete")) return;
          await api(`/school/lesson-plans/${id}`, { method: "DELETE" });
          location.hash = "#/plans";
        }) }, "Delete")),
      failed,
      h("form", { class: "plan-form", onsubmit: (e) => { e.preventDefault(); save(); } },
        h("section", { class: "card" },
          h("div", { class: "grid2" }, field("Lesson title", title), field("Day of the lesson", day)),
          h("div", { class: "grid2" }, field("Period (minutes)", minutes), h("div", {})),
          field("Objectives — at the end of the lesson students will be able to:", objectives, "One per line. Start with an action: define, calculate, compare …"),
          field("Teaching materials", materials, "One per line.")),
        h("section", { class: "card flush" },
          h("div", { class: "row pad" }, h("h2", {}, "The lesson, step by step"), total),
          h("div", { class: "scroll-x" }, h("table", { class: "table plan-steps" },
            h("thead", {}, h("tr", {}, h("th", {}, "Stage"), h("th", {}, "Minutes"), h("th", {}, "Teacher's activity"), h("th", {}, "Students' activity"))),
            h("tbody", {}, stepRows.map((r) => h("tr", {},
              h("th", {}, STAGES[r.stage]), h("td", {}, r.minutes), h("td", {}, r.teacher), h("td", {}, r.students))))))),
        h("section", { class: "card" },
          field("Questions to check understanding", assessment, "One per line."),
          field("Homework", homework),
          field("After the lesson (your reflection)", notes)),
        h("div", { class: "actions sticky-actions" }, saveBtn)),
    ];
  };

  // ---- someone else's plan (the director, a colleague)
  const reader = () => [
    pageHead(plan.title, `${plan.class.label} · ${plan.author.full_name}`,
      h("a", { class: "btn", href: "#/plans" }, "Back"), h("button", { class: "btn", onclick: () => printPlan(plan) }, "Print")),
    h("section", { class: "card" }, sheet(plan)),
  ];

  draw();
  return root;
}

/** The plan as it is printed and as the director reads it. */
function sheet(p) {
  const list = (items) => items.length ? h("ol", {}, items.map((x) => h("li", {}, x))) : h("p", { class: "muted" }, "–");
  const school = session.school?.name_en || "";
  return h("div", { class: "plan-sheet" },
    h("h1", {}, "Daily lesson plan"),
    h("table", { class: "plan-head" }, h("tbody", {},
      h("tr", {}, h("th", {}, "School"), h("td", {}, school), h("th", {}, "Teacher"), h("td", {}, p.author.full_name)),
      h("tr", {}, h("th", {}, "Subject"), h("td", {}, "Mathematics"), h("th", {}, "Grade and section"), h("td", {}, p.class.label)),
      h("tr", {}, h("th", {}, "Unit"), h("td", {}, `${p.unit.number}. ${p.unit.title}`), h("th", {}, "Lesson"), h("td", {}, `${p.section.number} ${p.section.title}`)),
      h("tr", {}, h("th", {}, "Day"), h("td", {}, p.lesson_on ? ecLabel(p.lesson_on) : ""), h("th", {}, "Period"), h("td", {}, `${p.period_minutes} minutes`)))),
    h("h2", {}, "Objectives"), h("p", {}, "At the end of the lesson students will be able to:"), list(p.objectives),
    h("h2", {}, "Teaching materials"), list(p.materials),
    h("h2", {}, "The lesson"),
    h("table", { class: "plan-table" },
      h("thead", {}, h("tr", {}, h("th", {}, "Stage"), h("th", {}, "Time"), h("th", {}, "Teacher's activity"), h("th", {}, "Students' activity"))),
      h("tbody", {}, p.steps.map((s) => h("tr", {}, h("th", {}, STAGES[s.stage]), h("td", {}, `${s.minutes}′`), h("td", {}, s.teacher), h("td", {}, s.students))))),
    h("h2", {}, "Questions to check understanding"), list(p.assessment),
    h("h2", {}, "Homework"), h("p", {}, p.homework || "–"),
    h("h2", {}, "After the lesson"), h("p", { class: "plan-notes" }, p.notes || ""),
    h("div", { class: "plan-sign" }, h("span", {}, "Teacher's signature: ____________"), h("span", {}, "Checked by: ____________")));
}

function printPlan(p) {
  printPages(h("div", { class: "print-pages" }, sheet(p)));
}
