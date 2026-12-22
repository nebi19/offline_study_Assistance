// Sharing packs: approved questions and lesson plans in one file, for a teacher at another school.
// The server keeps no file: opening a pack sends it once to look inside, and again to import.

import { api } from "../api.js";
import { busy, empty, field, h, input, mount, pageHead, toast } from "../ui.js";
import { download, myClasses } from "./shared.js";

const MAX_MB = 5; // the server checks too; this saves a long wait
const TABS = [["make", "Make a pack"], ["open", "Open a pack"]];

export async function renderPacks(tab) {
  const opening = tab === "open";
  return h("div", { class: "packs" },
    pageHead("Sharing packs", "Share questions and lesson plans with a teacher at another school. A pack is one file: carry it on a flash drive. No internet is needed."),
    h("nav", { class: "class-tabs", "aria-label": "Sharing packs" }, TABS.map(([id, label]) => {
      const active = (id === "open") === opening;
      return h("a", { href: `#/packs/${id}`, class: active ? "active" : "", "aria-current": active ? "page" : null }, label);
    })),
    opening ? openPack() : await makePack());
}

const checkbox = (attrs) => h("input", { type: "checkbox", ...attrs });
const tick = (box, label, hint) => h("label", { class: "check" }, box, h("span", {}, label, hint ? h("small", { class: "muted" }, hint) : null));
const count = (n, one, many) => h("span", { class: "pack-count" }, h("strong", {}, String(n)), " ", h("span", {}, n === 1 ? one : many));
const questionCount = (n) => count(n, "question", "questions");
const planCount = (n) => count(n, "lesson plan", "lesson plans");

// ----------------------------------------------------------------- make a pack

async function makePack() {
  const [{ units }, { plans: all }] = await Promise.all([api("/school/question-bank/units"), api("/school/lesson-plans?mine=true")]);
  const plans = all.filter((p) => p.state === "ready");
  const ready = units.filter((u) => u.counts.approved);
  if (!ready.length && !plans.length) {
    return empty("There is nothing to share yet. A pack can hold approved questions and lesson plans you wrote.",
      h("a", { class: "btn primary", href: "#/bank" }, "Question bank"), h("a", { class: "btn", href: "#/plans" }, "Lesson plans"));
  }

  const total = h("p", { class: "pack-total", role: "status" });
  const save = h("button", { class: "btn primary big", type: "submit" }, "Save the pack");
  const done = h("div", {});
  const refresh = () => {
    const questions = rows.reduce((n, r) => n + r.chosen(), 0), chosenPlans = planBoxes.filter((b) => b.checked).length;
    mount(total, h("span", {}, "In this pack:"), " ", questionCount(questions), " · ", planCount(chosenPlans));
    save.disabled = !questions && !chosenPlans;
    done.replaceChildren();
  };
  const rows = ready.map((u) => unitRow(u, refresh));
  const planBoxes = plans.map((p) => checkbox({ value: p.id, onchange: refresh }));
  const name = input("name", { required: true, minlength: 2, maxlength: 80, placeholder: "e.g. Grade 7 sets, term 1" });
  const note = h("textarea", { name: "note", rows: 2, maxlength: 500 });
  const showAuthor = checkbox({}), showSchool = checkbox({});

  const form = h("form", { class: "pack-form", onsubmit: (e) => {
    e.preventDefault();
    busy(save, async () => {
      const file = await download("/school/packs", { method: "POST", body: {
        name: name.value, note: note.value, units: rows.map((r) => r.value()).filter(Boolean),
        plan_ids: planBoxes.filter((b) => b.checked).map((b) => b.value),
        show_author: showAuthor.checked, show_school: showSchool.checked } });
      mount(done, saved(file));
      done.scrollIntoView({ block: "nearest" });
    });
  } },
  h("section", { class: "card" }, h("h2", {}, "1. Name the pack"),
    h("div", { class: "grid2" }, field("Name of the pack", name), field("Note for the other teacher (optional)", note))),
  h("section", { class: "card" }, h("h2", {}, "2. Choose questions"),
    ready.length ? rows.map((r) => r.node) : h("p", { class: "muted" }, "No unit has approved questions yet."),
    h("p", { class: "muted small" }, "Only approved questions can be shared. Units without any are not listed."),
    h("p", { class: "muted small" }, "Worksheets: a worksheet is printed from questions, so share its questions here. The other teacher can print the worksheet from them.")),
  h("section", { class: "card" }, h("h2", {}, "3. Choose lesson plans"),
    plans.length ? plans.map((p, i) => tick(planBoxes[i], p.title, `Grade ${p.class.grade} · Unit ${p.unit.number}: ${p.unit.title}`))
      : h("p", { class: "muted" }, "You have not written any lesson plans yet."),
    plans.length ? h("p", { class: "muted small" }, "The class, the date and your notes after the lesson are left out.") : null),
  h("section", { class: "card" }, h("h2", {}, "4. Save it"),
    h("p", { class: "muted small" }, "The pack holds no student or class information. Your name is included only if you tick it."),
    tick(showAuthor, "Show my name in the pack"), tick(showSchool, "Show the school's name in the pack"),
    total, h("div", { class: "actions start" }, save), done));
  refresh();
  return form;
}

/** One unit: tick it for all its approved questions, or open it and tick single ones. */
function unitRow(unit, changed) {
  let boxes = null;                     // one per question, once the unit has been opened
  const all = checkbox({ onchange: () => { boxes?.forEach((b) => { b.checked = all.checked; }); update(); } });
  const list = h("div", { class: "pack-questions" });
  const chosen = () => (boxes ? boxes.filter((b) => b.checked).length : all.checked ? unit.counts.approved : 0);
  const number = h("span", { class: "muted small" });
  const update = () => {
    if (boxes) { all.checked = chosen() === boxes.length; all.indeterminate = chosen() > 0 && !all.checked; }
    mount(number, chosen() ? `${chosen()} / ${unit.counts.approved}` : unit.counts.approved, " ", h("span", {}, "approved questions"));
    changed();
  };
  const load = async () => {
    const { questions } = await api(`/school/question-bank/units/${encodeURIComponent(unit.id)}/questions?status=approved`);
    boxes = questions.map((q) => checkbox({ value: q.id, checked: all.checked, onchange: update }));
    mount(list, questions.map((q, i) => tick(boxes[i], q.question, `✓ ${q.options[q.answer_index]}`)));
  };
  const single = h("details", { ontoggle: () => { if (single.open && !boxes) busy(null, load); } },
    h("summary", {}, "Choose single questions"), list);
  mount(number, unit.counts.approved, " ", h("span", {}, "approved questions"));
  return {
    chosen,
    value: () => (chosen() ? { unit_id: unit.id, question_ids: boxes ? boxes.filter((b) => b.checked).map((b) => b.value) : null } : null),
    node: h("div", { class: "pack-unit" },
      h("label", { class: "check" }, all, h("span", {}, h("strong", {}, `Grade ${unit.grade} · ${unit.label}`), h("br"), number)), single),
  };
}

const saved = (file) => h("div", { class: "card notice good" },
  h("h3", {}, "The pack is saved"),
  h("p", {}, h("span", {}, "Look for it in the Downloads folder of this computer:"), " ", h("strong", { class: "pack-file" }, file)),
  h("p", {}, "Copy it to a flash drive and give it to the other teacher. They open it on this same page, under \"Open a pack\"."));

// ----------------------------------------------------------------- open a pack

function openPack() {
  const result = h("div", { class: "pack-result" });
  const file = h("input", { type: "file", accept: ".studypack,.json", "aria-label": "Pack file", onchange: () => {
    const picked = file.files[0];
    result.replaceChildren();
    if (!picked) return;
    if (picked.size > MAX_MB * 1024 * 1024) return mount(result, problem("The file is too large to be a sharing pack (5 MB at most)"));
    busy(file, async () => {
      mount(result, h("p", { class: "muted", role: "status" }, h("span", { class: "spinner" }), " ", h("span", {}, "Opening the pack…")));
      try {
        const bytes = new Blob([await picked.arrayBuffer()]);   // kept here, so the flash drive may be taken out
        const [pack, classes] = await Promise.all([api("/school/packs/preview", { method: "POST", body: bytes }), myClasses({ groups: true })]);
        mount(result, packPreview(pack, bytes, classes, (report) => { file.value = ""; mount(result, imported(report)); result.scrollIntoView({ block: "nearest" }); }));
      } catch (err) {
        mount(result, problem(err.message));
      }
    });
  } });
  return h("div", {},
    h("section", { class: "card" }, h("h2", {}, "Choose the pack file"),
      h("p", { class: "muted small" }, "Its name ends in .studypack. You see what is inside first; nothing is added until you say so."), file),
    result);
}

const problem = (message) => h("section", { class: "card notice bad", role: "alert" },
  h("h3", {}, "This file could not be opened"), h("p", {}, message));

function packPreview(pack, bytes, classes, finished) {
  const unitBoxes = pack.units.map((u) => checkbox({ value: u.id, checked: u.new > 0, disabled: !u.new, onchange: () => refresh() }));
  const grades = [...new Set(pack.plans.filter((p) => p.usable).map((p) => p.unit.grade))].sort();
  const classOf = Object.fromEntries(grades.map((g) => [g, classes.filter((c) => c.grade === g)]));
  const usable = (p) => p.usable && classOf[p.unit.grade].length > 0;
  const planBoxes = pack.plans.map((p) => checkbox({ value: p.number, checked: usable(p) && !p.already_mine, disabled: !usable(p), onchange: () => refresh() }));
  // The teacher says which class; with a single class of the grade there is nothing to ask.
  const classSel = Object.fromEntries(grades.filter((g) => classOf[g].length).map((g) => [g,
    h("select", { onchange: () => refresh() }, classOf[g].length > 1 ? h("option", { value: "" }, "Choose a class") : null,
      classOf[g].map((c) => h("option", { value: c.id }, c.label)))]));
  const classField = Object.fromEntries(Object.entries(classSel).map(([g, sel]) => [g, field(`Grade ${g} lesson plans are for class`, sel)]));

  const add = h("button", { class: "btn primary big", type: "button", onclick: () => busy(add, async () => {
    const q = new URLSearchParams();
    unitBoxes.filter((b) => b.checked).forEach((b) => q.append("unit_id", b.value));
    chosenPlans().forEach((p) => q.append("plan", p.number));
    planGrades().forEach((g) => q.append("class_id", classSel[g].value));
    if (planGrades().some((g) => !classSel[g].value)) { toast("Choose a class for the lesson plans", "bad"); return; }
    finished(await api(`/school/packs/import?${q}`, { method: "POST", body: bytes }));
  }) }, "Add to this school");
  const total = h("p", { class: "pack-total", role: "status" });
  const chosenPlans = () => pack.plans.filter((_, i) => planBoxes[i].checked);
  const planGrades = () => [...new Set(chosenPlans().map((p) => p.unit.grade))];
  const refresh = () => {
    const questions = pack.units.reduce((n, u, i) => n + (unitBoxes[i].checked ? u.new : 0), 0);
    mount(total, h("span", {}, "To add:"), " ", questionCount(questions), " · ", planCount(chosenPlans().length));
    add.disabled = !unitBoxes.some((b) => b.checked) && !chosenPlans().length;
    for (const [g, node] of Object.entries(classField)) node.hidden = !planGrades().includes(g);
  };

  const from = [pack.author, pack.school].filter(Boolean).join(", ");
  const view = h("div", {},
    h("section", { class: "card" }, h("h2", {}, h("span", { translate: "no" }, pack.name)),
      from ? h("p", { class: "muted" }, h("span", {}, "From:"), ` ${from}`) : null,
      pack.note ? h("p", { class: "pack-note" }, pack.note) : null,
      pack.different_titles.length ? h("div", { class: "consent" },
        h("strong", {}, "Some units have another name in the other school's textbook. Check that these are the same lessons:"),
        h("ul", {}, pack.different_titles.map((d) => h("li", {}, h("span", {}, "Here:"), ` Grade ${d.grade} · ${d.here}. `, h("span", {}, "In the pack:"), ` ${d.in_pack}`)))) : null,
      pack.unknown_units.length ? h("div", { class: "consent" },
        h("strong", {}, "These units are not on this computer, so their questions are left out:"),
        h("ul", {}, pack.unknown_units.map((u) => h("li", {}, u.label, " · ", questionCount(u.questions))))) : null),
    pack.units.length ? h("section", { class: "card" }, h("h2", {}, "Questions"), pack.units.map((u, i) => packUnit(u, unitBoxes[i])),
      h("p", { class: "muted small" }, "New questions wait for approval in the Question bank. Students do not see them before that.")) : null,
    pack.plans.length ? h("section", { class: "card" }, h("h2", {}, "Lesson plans"),
      pack.plans.map((p, i) => packPlan(p, planBoxes[i], usable(p))), h("div", { class: "grid2" }, Object.values(classField))) : null,
    h("section", { class: "card" }, total, h("div", { class: "actions start" }, add)));
  refresh();
  return view;
}

function packUnit(unit, box) {
  return h("div", { class: "pack-unit" },
    h("label", { class: "check" }, box, h("span", {}, h("strong", {}, `Grade ${unit.grade} · ${unit.label}`), h("br"),
      h("span", { class: "muted small pack-counts" }, count(unit.new, "new", "new"),
        unit.already_here ? count(unit.already_here, "already here", "already here") : null,
        unit.unusable ? count(unit.unusable, "not usable", "not usable") : null))),
    unit.samples.length ? h("details", {}, h("summary", {}, "See some of the questions"), h("div", { class: "bank-list" }, unit.samples.map((q) =>
      h("article", { class: "bank-q" }, h("p", { class: "q" }, q.question),
        h("ol", { class: "opts", type: "A" }, q.options.map((o, i) => h("li", { class: i === q.answer_index ? "correct" : "" }, o,
          i === q.answer_index ? h("span", { class: "sr-only" }, " (correct)") : null))),
        q.explanation ? h("p", { class: "muted small" }, "Why: ", q.explanation) : null)))) : null);
}

function packPlan(plan, box, usable) {
  const why = !plan.unit ? "This lesson is not in the textbooks on this computer."
    : !plan.usable ? "This lesson plan cannot be used."
    : !usable ? "You have no class of this grade."
    : plan.already_mine ? "You already have this lesson plan." : null;
  return h("div", { class: "pack-unit" },
    tick(box, h("strong", {}, plan.title), plan.unit ? `Grade ${plan.unit.grade} · ${plan.unit.label} · ${plan.period_minutes} min` : null),
    why ? h("p", { class: "small pack-why" }, why) : null,
    plan.objectives.length ? h("details", {}, h("summary", {}, "See the objectives"), h("ul", {}, plan.objectives.map((o) => h("li", {}, o)))) : null);
}

function imported(r) {
  return h("section", { class: "card notice good", role: "status" }, h("h2", {}, "Added to this school"),
    h("ul", {},
      h("li", {}, questionCount(r.questions), r.questions ? [" · ", h("span", {}, "waiting for approval")] : null),
      h("li", {}, planCount(r.plans)),
      r.duplicates ? h("li", {}, count(r.duplicates, "already here, left out", "already here, left out")) : null,
      r.unusable ? h("li", {}, count(r.unusable, "not usable, left out", "not usable, left out")) : null),
    h("div", { class: "actions start" },
      r.questions ? h("a", { class: "btn primary", href: "#/bank" }, "Go to the Question bank") : null,
      r.plans ? h("a", { class: "btn", href: "#/plans" }, "Go to Lesson plans") : null));
}
