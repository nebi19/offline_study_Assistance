// Questions for the teacher: what students of a class asked from their lessons.
// Answer one, or tick similar ones and answer them with one text.

import { api, can } from "../api.js";
import { language } from "../i18n.js";
import { busy, confirmDialog, ecLabel, empty, field, formDialog, h, pageHead, toast } from "../ui.js";
import { classTabs, myClasses, pickClass } from "./shared.js";

const ANSWERED_SHOWN = 10;      // older answers wait behind "Show all"

const say = (en, am) => (language() === "am" ? am : en);
const refresh = () => window.dispatchEvent(new HashChangeEvent("hashchange"));
const waitingCount = (n) => say(n === 1 ? "1 question" : `${n} questions`, `${n} ጥያቄ${n === 1 ? "" : "ዎች"}`);
const isPlain = (number) => String(number).startsWith("S");      // a section the book gives no number

export async function renderQuestions(classId) {
  const classes = await myClasses({ groups: true });
  const head = pageHead("Student questions",
    "Students send these from their lessons. Classmates can read the question and your answer, but never see who asked.");
  if (!classes.length) return h("div", {}, head, empty("You have no classes yet. Ask the administrator to assign your classes."));
  const current = pickClass(classes, classId);
  const [box, { classes: waiting }] = await Promise.all([
    api(`/school/questions/classes/${current.id}`), api("/school/questions/waiting")]);
  const count = Object.fromEntries(waiting.map((c) => [c.id, c.waiting]));
  return h("div", {}, head,
    classTabs(classes.map((c) => (count[c.id] ? { ...c, label: `${c.label} (${count[c.id]})` } : c)), current.id, "questions"),
    waitingPart(box), answeredPart(box));
}

/** For Home: which classes have questions waiting, or nothing. */
export async function waitingNotice() {
  if (!can("units.manage")) return null;
  const { classes } = await api("/school/questions/waiting").catch(() => ({ classes: [] }));
  if (!classes.length) return null;
  return h("section", { class: "card notice asked-notice" },
    h("strong", {}, "Students are waiting for your answer"),
    h("div", { class: "row wrap" }, classes.map((c) =>
      h("a", { class: "btn small-btn", href: `#/questions/${c.id}` }, `${c.label}: ${waitingCount(c.waiting)}`))));
}

// ------------------------------------------------------------------ waiting

function waitingPart(box) {
  const all = box.waiting.flatMap((lesson) => lesson.questions);
  if (!all.length) return empty("No questions are waiting.");
  const chosen = new Set();
  const chosenText = h("strong", {});
  const bar = h("div", { class: "card asked-bar", hidden: true }, chosenText,
    h("button", { class: "btn primary", onclick: () => answerDialog(box, all.filter((q) => chosen.has(q.id))) }, "Answer them together"));
  const tick = (q, on) => {
    on ? chosen.add(q.id) : chosen.delete(q.id);
    bar.hidden = !chosen.size;
    chosenText.textContent = say(`${chosen.size} chosen`, `${chosen.size} ተመርጠዋል`);
  };
  return h("section", {},
    h("h2", { class: "section-title" }, "Waiting for an answer"),
    all.length > 1 ? h("p", { class: "muted small asked-hint" }, "Did several students ask the same thing? Tick their questions and answer them once.") : null,
    box.waiting.map((lesson) => h("article", { class: "card" }, lessonTitle(lesson),
      h("ul", { class: "asked-list" }, lesson.questions.map((q) => h("li", {},
        all.length > 1 ? h("input", { type: "checkbox", "aria-label": q.text, onchange: (e) => tick(q, e.target.checked) }) : null,
        h("div", { class: "grow" }, h("p", { class: "asked-text" }, q.text), askedBy(q)),
        h("div", { class: "asked-actions" },
          h("button", { class: "btn small-btn primary", onclick: () => answerDialog(box, [q]) }, "Answer"),
          removeButton(q))))))),
    bar);
}

function answerDialog(box, questions, now = null) {
  const several = questions.length > 1;
  const scope = (value, label, hint) => h("label", { class: "check" },
    h("input", { type: "radio", name: "scope", value, checked: (value === "class") === (now?.whole_class ?? true) }),
    h("span", {}, label, h("small", { class: "muted" }, hint)));
  formDialog(now ? "Change the answer" : "Your answer", [
    h("ul", { class: "asked-quotes" }, questions.map((q) => h("li", { class: "asked-text" }, q.text))),
    field("Answer", h("textarea", { class: "asked-box", name: "answer", rows: 6, required: true, maxlength: box.answer_length, value: now?.answer ?? "" })),
    h("div", { role: "radiogroup", "aria-label": "Who sees it" },
      scope("class", "The whole class sees it", "Classmates read the question and the answer, without a name."),
      scope("asked", several ? "Only the students who asked" : "Only this student", "Nobody else in the class sees it.")),
  ], async (d) => {
    const body = { answer: d.answer, whole_class: d.scope === "class" };
    if (now) await api(`/school/questions/${questions[0].id}/answer`, { method: "PUT", body });
    else await api("/school/questions/answers", { method: "POST", body: { ...body, question_ids: questions.map((q) => q.id) } });
    toast(now ? "Saved." : "Your answer was sent.");
    refresh();
  }, now ? "Save" : "Send the answer");
}

// ----------------------------------------------------------------- answered

function answeredPart(box) {
  if (!box.answered.length) return null;
  const list = h("div", {}, box.answered.slice(0, ANSWERED_SHOWN).map((a) => answeredCard(box, a)));
  const more = box.answered.length > ANSWERED_SHOWN
    ? h("button", { class: "btn", onclick: () => { list.append(...box.answered.slice(ANSWERED_SHOWN).map((a) => answeredCard(box, a))); more.remove(); } }, "Show all")
    : null;
  return h("section", {}, h("h2", { class: "section-title" }, "Answered"), list, more ? h("div", { class: "asked-more" }, more) : null);
}

const answeredCard = (box, a) => h("article", { class: "card" }, lessonTitle(a),
  h("ul", { class: "asked-list" }, a.questions.map((q) => h("li", {},
    h("div", { class: "grow" }, h("p", { class: "asked-text" }, q.text), askedBy(q)),
    h("div", { class: "asked-actions" }, removeButton(q))))),
  h("div", { class: "asked-answer" },
    h("p", { class: "asked-text" }, a.answer),
    h("div", { class: "row wrap" },
      h("small", { class: "muted" }, a.teacher ? `${a.teacher} · ${ecLabel(a.answered)}` : ecLabel(a.answered)),
      h("span", { class: `chip ${a.whole_class ? "good" : ""}` },
        a.whole_class ? "The whole class sees it" : a.questions.length > 1 ? "Only the students who asked" : "Only this student"),
      h("button", { class: "link", onclick: () => answerDialog(box, a.questions, a) }, "Change the answer"))));

// ------------------------------------------------------------------- pieces

const lessonTitle = ({ unit, section }) => h("header", { class: "asked-lesson" },
  h("strong", {}, section ? (isPlain(section.number) ? section.title : `${section.number} ${section.title}`) : unit?.title || "A lesson no longer in the textbook"),
  unit ? h("small", { class: "muted" }, say(`Grade ${unit.grade} · Unit ${unit.number}`, `${unit.grade}ኛ ክፍል · ምዕራፍ ${unit.number}`)) : null);

const askedBy = (q) => h("small", { class: "muted" }, h("span", {}, q.student || "Former student"), ` · ${ecLabel(q.asked)}`);

const removeButton = (q) => h("button", { class: "link danger", onclick: async (e) => {
  const button = e.currentTarget;
  if (!await confirmDialog("Remove this question? It disappears for the student and the class. The activity log keeps that you removed it, not what it said.", "Remove")) return;
  busy(button, async () => { await api(`/school/questions/${q.id}`, { method: "DELETE" }); toast("Removed."); refresh(); });
} }, "Remove");
