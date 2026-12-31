// What a class answered in one piece of work: every student against every question.
// Press a mark or a name to read that student's answers and leave them a short note.

import { api, can } from "../api.js";
import { language } from "../i18n.js";
import { busy, empty, h, pageHead, toast } from "../ui.js";
import { practiceButton } from "./practice.js";

const MARKS = {
  right: ["✓", "Right", "mastered"],
  wrong: ["✗", "Wrong", "struggling"],
  unsure: ["?", "For you to judge", "to-judge"],
};
const MAX_NOTE = 500;
/** The number printed in the book, when it is not simply the place in this list. */
const ownLabel = (q, i) => (q.label && q.label.replace(/\W/g, "") !== String(i + 1) ? `${q.label} ` : "");
const say = (en, am) => (language() === "am" ? am : en);

export async function renderAnswers(assignmentId) {
  const data = await api(`/school/assignments/${assignmentId}/answers`);
  const { items, students, assignment } = data;
  const done = students.filter((s) => Object.keys(s.answers).length);
  const head = pageHead(assignment.title, `${data.class.label} · ${say(`${done.length} of ${students.length} students have answered`, `ከ${students.length} ተማሪዎች ${done.length} መልሰዋል`)}`,
    h("a", { class: "btn no-print", href: `#/learning/${data.class.id}` }, "Class work"),
    h("button", { class: "btn no-print", onclick: () => window.print() }, "Print"));
  if (!done.length) return h("div", {}, head, empty("Nobody has answered yet. The answers appear here as students work."));

  const detail = h("div", { class: "answer-detail" });
  const buttons = new Map();
  const open = (student, key = "") => {
    detail.replaceChildren(studentCard(student, data, (note) => {
      student.note = note;
      buttons.get(student.id).replaceChildren(name(student));
    }));
    detail.scrollIntoView({ behavior: "smooth", block: "nearest" });
    detail.querySelector(key ? `[data-key="${CSS.escape(key)}"]` : "h2")?.focus();
  };
  const name = (s) => h("span", {}, `${s.roster_no}. ${s.full_name}`, s.note ? h("span", { class: "chip accent-chip" }, "Note") : null);

  const grid = h("table", { class: "table compact mastery" },
    h("thead", {}, h("tr", {}, h("th", { class: "sticky" }, "Student"),
      items.map((q, i) => h("th", { class: "mastery-unit", title: `${q.label} ${q.text}`.trim() }, String(i + 1))), h("th", { class: "num" }, "Right"))),
    h("tbody", {}, students.map((s) => {
      const button = h("button", { class: "link", type: "button", onclick: () => open(s) }, name(s));
      buttons.set(s.id, button);
      return h("tr", {}, h("th", { class: "sticky" }, button),
        items.map((q, i) => {
          const a = s.answers[q.key];
          if (!a) return h("td", { class: "mastery-cell not_started", title: "No answer" }, "·");
          const [sign, word, tone] = MARKS[a.mark];
          return h("td", { class: `mastery-cell ${tone}` }, h("button", { type: "button", class: "cell-btn", title: `${s.full_name} · ${i + 1}: ${a.given || "–"}`,
            "aria-label": `${s.full_name}, ${i + 1}: ${word}`, onclick: () => open(s, q.key) }, sign));
        }),
        h("td", { class: "num" }, Object.keys(s.answers).length ? h("strong", {}, String(Object.values(s.answers).filter((a) => a.mark === "right").length)) : "–"));
    })));

  const wrongOn = (key) => students.filter((s) => s.answers[key]?.mark === "wrong").map((s) => s.id);
  const toJudge = (key) => students.filter((s) => s.answers[key]?.mark === "unsure").length;
  const questions = h("table", { class: "table compact" },
    h("thead", {}, h("tr", {}, h("th", {}, "No."), h("th", {}, "Question"), h("th", { class: "num" }, "Right"), h("th", {}, "Most common wrong answer"), h("th", {}, ""))),
    h("tbody", {}, items.map((q, i) => {
      const missed = wrongOn(q.key);
      return h("tr", { class: q.answered >= 3 && missed.length / q.answered > 0.5 ? "bad-row" : "" },
        h("td", {}, i + 1),
        h("td", {}, q.context ? h("div", { class: "muted small" }, q.context) : null, h("strong", {}, ownLabel(q, i)), q.text),
        h("td", { class: "num" }, q.answered ? `${q.right}/${q.answered}` : "–", toJudge(q.key) ? h("div", { class: "muted small", title: "For you to judge" }, `${toJudge(q.key)} ?`) : null),
        h("td", {}, q.common_wrong ? `${q.common_wrong} (${q.common_wrong_count})` : "–"),
        h("td", {}, missed.length && can("units.manage") && assignment.unit
          ? practiceButton({ classId: data.class.id, students: missed, unitId: assignment.unit.id, sectionId: assignment.section?.id || "" },
            say(`Practice for ${missed.length} student${missed.length === 1 ? "" : "s"}`, `ልምምድ ለ${missed.length} ተማሪዎች`)) : null));
    })));

  return h("div", {}, head,
    h("div", { class: "mastery-legend" }, Object.values(MARKS).map(([sign, word, tone]) => h("span", {}, h("i", { class: `mastery-cell ${tone}` }, sign), word))),
    h("section", { class: "card flush" }, h("div", { class: "scroll-x" }, grid)),
    h("p", { class: "muted small no-print" }, "Press a mark or a name to read the answers and write a note."),
    detail,
    h("section", { class: "card" }, h("h2", {}, "Question by question"), h("div", { class: "scroll" }, questions)));
}

function studentCard(s, data, onNote) {
  const answers = data.items.map((q, i) => [q, i, s.answers[q.key]]).filter(([, , a]) => a);
  const text = h("textarea", { rows: 2, maxlength: MAX_NOTE, "aria-label": "Note to the student", placeholder: "e.g. Good start. Look at 3 again: square first, then add." });
  text.value = s.note?.text || "";
  const save = h("button", { class: "btn primary", type: "button", onclick: () => busy(save, async () => {
    const { note } = await api(`/school/assignments/${data.assignment.id}/notes/${s.id}`, { method: "PUT", body: { text: text.value } });
    onNote(note);
    toast(note ? "Note saved. The student sees it on their page." : "Note removed");
  }) }, "Save note");
  return h("section", { class: "card" }, h("h2", { tabindex: "-1" }, `${s.roster_no}. ${s.full_name}`),
    answers.length ? h("ul", { class: "answer-list" }, answers.map(([q, i, a]) => h("li", { dataset: { key: q.key }, tabindex: "-1" },
      h("i", { class: `mastery-cell ${MARKS[a.mark][2]}`, title: MARKS[a.mark][1] }, MARKS[a.mark][0]),
      h("div", {}, h("p", {}, h("strong", {}, `${i + 1}. `), ownLabel(q, i), q.text),
        h("p", {}, h("span", { class: "muted" }, "Answered"), ": ", a.saved ? h("strong", {}, a.given || "–") : h("span", { class: "muted" }, "not kept"),
          a.mark !== "right" && a.right ? [" · ", h("span", { class: "muted" }, "Right answer"), ": ", a.right] : null,
          a.tries > 1 ? h("span", { class: "muted" }, ` · ${say(`${a.tries} tries`, `${a.tries} ሙከራዎች`)}`) : null)))))
      : h("p", { class: "muted" }, "No answers yet."),
    can("units.manage") ? h("div", { class: "note-form no-print" }, h("label", { class: "field" }, h("span", { class: "label" }, "Note to the student"), text),
      h("div", { class: "actions" }, save)) : s.note ? h("p", {}, s.note.text) : null);
}
