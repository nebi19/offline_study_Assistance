// Question bank: the AI writes quiz questions in the background, a reviewer approves
// them, and students then get quizzes at once from approved questions.

import { api, can } from "../api.js";
import { busy, empty, field, formData, h, input, pageHead, select, toast } from "../ui.js";
import { download, recall, remember } from "./shared.js";

const MIN_READY = 3; // matches MIN_BANK_QUIZ on the server
const STATUS = [["draft", "To review"], ["approved", "Approved"], ["rejected", "Rejected"]];
const CHECKED = { calculator: "Answer computed", model: "Answer checked by the AI", teacher: "Written by a teacher" };

export async function renderBank(unitId, status) {
  const { units, write_ahead: ahead } = await api("/school/question-bank/units");
  if (!units.length) return h("div", {}, pageHead("Question bank"), empty("No textbook units are loaded on this computer."));
  unitId = units.some((u) => u.id === unitId) ? unitId : (units.find((u) => u.id === recall("bankUnit"))?.id || units[0].id);
  remember("bankUnit", unitId);
  status = STATUS.some(([s]) => s === status) ? status : "draft";
  const reviewer = can("question_bank.approve");

  const [{ unit, questions }, { jobs }] = await Promise.all([
    api(`/school/question-bank/units/${encodeURIComponent(unitId)}/questions`),
    api("/school/question-bank/jobs"),
  ]);
  const box = h("div", {});
  const refresh = async (s = status) => box.replaceWith(await renderBank(unitId, s));
  const counts = units.find((u) => u.id === unitId).counts;

  // ----------------------------------------------------------- unit picker
  const grades = [...new Set(units.map((u) => u.grade))];
  const picker = h("aside", { class: "card bank-units" }, grades.map((g) => [
    h("h3", {}, `Grade ${g}`),
    h("ul", { class: "plain" }, units.filter((u) => u.grade === g).map((u) => h("li", {},
      h("a", { href: `#/bank/${encodeURIComponent(u.id)}`, class: u.id === unitId ? "active" : "" },
        h("span", { class: "grow" }, u.label),
        u.counts.draft ? h("span", { class: "chip accent-chip", title: "Waiting for review" }, u.counts.draft) : null,
        h("span", { class: `chip ${u.ready ? "good" : ""}`, title: "Approved questions" }, `${u.counts.approved} ✓`))))),
  ]));

  // ------------------------------------------------------- AI generation
  const running = jobs.find((j) => j.target === unitId && (j.state === "queued" || j.state === "running"));
  const last = jobs.find((j) => j.target === unitId && (j.state === "done" || j.state === "failed"));
  const countSel = select("count", [3, 5, 8, 10].map((n) => [String(n), `${n} questions`]), "5", { "aria-label": "How many questions" });
  const generate = h("section", { class: "card" },
    h("h2", {}, "Write questions with the AI"),
    h("p", { class: "muted small" },
      "The AI writes questions from the textbook and checks each answer (with a calculator, or by answering it again without the key). ",
      "It takes a few minutes; you can leave this page meanwhile. New questions wait here for review."),
    running
      ? h("p", { class: "job running", role: "status" }, h("span", { class: "spinner" }), running.state === "queued" ? " Waiting for the AI…" : " The AI is writing questions…")
      : h("div", { class: "actions" }, countSel, h("button", { class: "btn primary", onclick: (e) => busy(e.target, async () => {
          await api(`/school/question-bank/units/${encodeURIComponent(unitId)}/generate`, { method: "POST", body: { count: Number(countSel.value) } });
          toast("The AI started writing questions");
          await refresh();
        }) }, "Write questions")),
    !running && last ? h("p", { class: last.state === "failed" ? "bad-text small" : "muted small" },
      last.state === "failed" ? `Last try failed: ${last.message}` : `Last run: ${last.message}`) : null);
  generate.append(reviewer
    ? h("label", { class: "check small" }, h("input", { type: "checkbox", checked: ahead, onchange: (e) => busy(null, async () => {
        const on = e.target.checked;
        await api("/school/question-bank/write-ahead", { method: "PUT", body: { on } });
        toast(on ? "The AI will write questions while nobody uses the app" : "The AI writes questions only when asked");
      }) }), h("span", {}, "Write questions by itself while nobody uses the app", h("small", { class: "muted" }, "Up to 10 per unit, for the grades with classes. They wait here for review.")))
    : h("p", { class: "muted small" }, ahead ? "The AI also writes questions by itself while nobody uses the app." : ""));
  if (running) poll(box, unitId, refresh);

  // ------------------------------------------------------------- questions
  const tabs = h("nav", { class: "class-tabs", "aria-label": "Question status" }, STATUS.map(([s, label]) =>
    h("a", { href: `#/bank/${encodeURIComponent(unitId)}/${s}`, class: s === status ? "active" : "" }, `${label} (${counts[s] || 0})`)));
  const shown = questions.filter((q) => q.status === status);
  const list = h("div", { class: "bank-list" }, shown.length ? shown.map((q, i) => questionCard(q, i + 1, unit, reviewer, refresh))
    : h("p", { class: "muted" }, status === "draft" ? "Nothing waiting for review." : "None yet."));

  const ready = (counts.approved || 0) >= MIN_READY;
  box.append(
    pageHead("Question bank", reviewer ? "Approve questions before students see them. Quizzes from approved questions start at once."
      : "Write or generate questions; an academic lead approves them before students see them."),
    h("div", { class: "bank-layout" }, picker, h("div", { class: "grow" },
      h("section", { class: `card notice ${ready ? "good" : ""}` },
        h("strong", {}, unit.label), " · ",
        ready ? `Students get instant quizzes from ${counts.approved} approved questions.`
          : `${counts.approved || 0} of ${MIN_READY} approved questions needed for instant quizzes. Until then you cannot set a quiz on this unit, and the AI writes students\u2019 own practice quizzes (a few minutes each).`),
      generate,
      h("section", { class: "card" }, h("h2", {}, "Questions"), tabs, list,
        h("details", { class: "add-question" }, h("summary", {}, "Write a question yourself"),
          questionForm(unit, null, async (body) => {
            await api(`/school/question-bank/units/${encodeURIComponent(unitId)}/questions`, { method: "POST", body });
            toast("Question added; it waits for review");
            await refresh("draft");
          }))),
      sharing(unit, reviewer, () => refresh()))));
  return box;
}

function questionCard(q, n, unit, reviewer, refresh) {
  const card = h("article", { class: "bank-q" });
  const editable = reviewer || q.status === "draft";
  const view = () => [
    h("p", { class: "q" }, h("strong", {}, `${n}. `), q.question),
    h("ol", { class: "opts", type: "A" }, q.options.map((o, i) =>
      h("li", { class: i === q.answer_index ? "correct" : "" }, o, i === q.answer_index ? h("span", { class: "sr-only" }, " (correct)") : null))),
    q.explanation ? h("p", { class: "muted small" }, "Why: ", q.explanation) : null,
    h("div", { class: "meta" },
      h("span", { class: "chip" }, CHECKED[q.checked_by] || q.checked_by),
      q.source?.section ? h("span", { class: "muted small" }, `§ ${q.source.section}${q.source.page ? ` · p. ${q.source.page}` : ""}`) : null,
      q.source?.pack ? h("span", { class: "chip" }, h("span", {}, "From pack:"), ` ${q.source.pack}`) : null,
      h("span", { class: "grow" }),
      editable ? h("button", { class: "link", onclick: () => mountEdit() }, "Edit") : null,
      reviewer && q.status !== "rejected" ? h("button", { class: "btn", onclick: (e) => review(e.target, false) }, "Reject") : null,
      reviewer && q.status !== "approved" ? h("button", { class: "btn primary", onclick: (e) => review(e.target, true) }, "Approve") : null),
  ];
  const review = (btn, approve) => busy(btn, async () => {
    await api(`/school/question-bank/questions/${q.id}/review`, { method: "POST", body: { approve } });
    toast(approve ? "Approved: students can get this question" : "Rejected");
    await refresh();
  });
  const mountEdit = () => card.replaceChildren(questionForm(unit, q, async (body) => {
    await api(`/school/question-bank/questions/${q.id}`, { method: "PUT", body });
    toast("Saved");
    await refresh();
  }, () => card.replaceChildren(...view().filter(Boolean))));
  card.append(...view().filter(Boolean));
  return card;
}

function questionForm(unit, q, save, cancel) {
  const letters = ["A", "B", "C", "D"];
  const form = h("form", { class: "question-form", onsubmit: (e) => {
    e.preventDefault();
    const d = formData(form);
    busy(form.querySelector("button[type=submit]"), () => save({
      question: d.question, options: letters.map((_, i) => d[`option${i}`]), answer_index: Number(d.answer),
      explanation: d.explanation, section_id: d.section_id || null,
    }));
  } },
  field("Question", h("textarea", { name: "question", rows: 2, required: true, maxlength: 600 }, q?.question || "")),
  h("fieldset", { class: "options" }, h("legend", {}, "Options: tick the correct one"),
    letters.map((l, i) => h("label", { class: "option-row" },
      h("input", { type: "radio", name: "answer", value: String(i), required: true, checked: q ? q.answer_index === i : false, "aria-label": `Option ${l} is correct` }),
      h("span", { class: "letter" }, l),
      input(`option${i}`, { required: true, maxlength: 200, value: q?.options[i] || "", "aria-label": `Option ${l}` })))),
  h("div", { class: "grid2" },
    field("Explanation (optional)", input("explanation", { maxlength: 1000, value: q?.explanation || "" })),
    field("Section", select("section_id", [["", "Whole unit"], ...unit.sections.map((s) => [s.id, `${s.number} ${s.title}`])], q?.section_id || ""))),
  h("div", { class: "actions" },
    cancel ? h("button", { class: "btn", type: "button", onclick: cancel }, "Cancel") : null,
    h("button", { class: "btn primary", type: "submit" }, q ? "Save" : "Add question")));
  return form;
}

// While the AI is writing, check every few seconds and redraw when it is done.
function poll(box, unitId, refresh) {
  const timer = setInterval(async () => {
    if (!box.isConnected) return clearInterval(timer);
    try {
      const { jobs } = await api("/school/question-bank/jobs");
      const job = jobs.find((j) => j.target === unitId);
      if (job && (job.state === "done" || job.state === "failed")) {
        clearInterval(timer);
        toast(job.state === "done" ? job.message : `The AI could not write questions: ${job.message}`, job.state === "done" ? "good" : "bad");
        await refresh("draft");
      }
    } catch { clearInterval(timer); }
  }, 4000);
}

/** Question packs: approved questions in a file, to carry to another school on a USB stick. */
function sharing(unit, reviewer, refresh) {
  const file = h("input", { type: "file", accept: ".json,application/json", "aria-label": "Question pack file" });
  const approve = h("input", { type: "checkbox" });
  const result = h("p", { class: "small", role: "status" });
  return h("section", { class: "card" }, h("h2", {}, "Share with another school"),
    h("p", { class: "muted small" }, "Save the approved questions to a file, copy it to a USB stick, and import it in the other school's app. Names of staff are not included."),
    h("div", { class: "actions", style: "justify-content:flex-start" },
      h("button", { class: "btn", type: "button", onclick: (e) => busy(e.target, () => download(`/school/question-bank/export?unit_id=${encodeURIComponent(unit.id)}`)) }, `Save ${unit.label.split(":")[0]}`),
      h("button", { class: "btn", type: "button", onclick: (e) => busy(e.target, () => download("/school/question-bank/export")) }, "Save all units")),
    h("div", { class: "inline-form" }, field("Import a question pack", file),
      reviewer ? h("label", { class: "check" }, approve, h("span", {}, "Approve them at once", h("small", { class: "muted" }, "Otherwise they wait here for review."))) : null,
      h("button", { class: "btn primary", type: "button", onclick: (e) => busy(e.target, async () => {
        if (!file.files[0]) { toast("Choose the file first", "bad"); return; }
        const r = await api(`/school/question-bank/import?approve=${reviewer && approve.checked}`, { method: "POST", body: file.files[0] });
        const extra = [r.duplicates && `${r.duplicates} already here`, r.unknown_units && `${r.unknown_units} for units not on this computer`,
          r.unusable && `${r.unusable} unusable`].filter(Boolean);
        result.textContent = `${r.added} ${r.added === 1 ? "question" : "questions"} added${r.approved ? " and approved" : ", waiting for review"}${extra.length ? ` (${extra.join(", ")})` : ""}.`;
        toast(result.textContent);
        file.value = "";
        if (r.added) setTimeout(refresh, 1500);
      }) }, "Import")),
    result);
}
