// How a class is learning, section by section; and one student's page.

import { api, can } from "../api.js";
import { busy, empty, h, pageHead, when } from "../ui.js";
import { practiceButton } from "./practice.js";
import { ago, classTabs, currentYear, download, myClasses, percent, periodPicker, periodQuery, pickClass, workMark } from "./shared.js";

export async function renderInsights(classId) {
  const [classes, year] = await Promise.all([myClasses(), currentYear()]);
  if (!classes.length) return h("div", {}, pageHead("Insights"), empty("There are no classes for you yet."));
  const section = pickClass(classes, classId);
  const data = await api(`/school/classes/${section.id}/insights?${periodQuery()}`);
  const box = h("div", {});
  const refresh = async () => box.replaceWith(await renderInsights(section.id));
  const active = data.units.filter((u) => used(u) || u.sections.some((s) => s.read_by));
  const weak = active.flatMap((u) => u.sections.filter((s) => s.weak).map((s) => ({ ...s, unit: u.label, unit_id: u.id })));

  box.append(...[
    pageHead("Insights", `${section.label} · ${data.students} students`,
      h("a", { class: "btn no-print", href: `#/live/${section.id}` }, "Live class"),
      h("button", { class: "btn no-print", onclick: () => window.print() }, "Print"),
      h("button", { class: "btn no-print", onclick: (e) => busy(e.target, () => download(`/school/classes/${section.id}/insights.xlsx?${periodQuery()}`)) }, "Excel")),
    classTabs(classes, section.id, "insights"),
    periodPicker(year, refresh),
    weak.length ? h("section", { class: "card notice bad" }, h("h2", {}, "Needs attention"),
      h("p", { class: "muted small" }, "Sections with the lowest share of right answers (at least 5 answers, below 60%)."),
      h("ul", { class: "work-list" }, weak.map((s) => h("li", {}, h("span", { class: "chip bad-chip" }, percent(s.score)),
        h("div", { class: "grow" }, h("strong", {}, s.title), h("small", { class: "muted" }, s.unit)),
        can("units.manage") ? practiceButton({ classId: section.id, unitId: s.unit_id, sectionId: s.id || "" }) : null,
        can("units.manage") && s.id ? h("a", { class: "btn small no-print", href: `#/worksheets/${encodeURIComponent(s.unit_id)}/${encodeURIComponent(s.id)}`,
          title: "A worksheet with this section's exercises" }, "Print practice") : null)))) : null,
    data.signed_in && data.inactive.length ? h("section", { class: "card" }, h("h2", {}, `Not active for two weeks (${data.inactive.length})`),
      h("ul", { class: "chips" }, data.inactive.map((s) => h("li", { class: "chip" },
        h("a", { href: `#/student/${s.id}` }, `${s.roster_no}. ${s.full_name}`), h("small", { class: "muted" }, ` ${ago(s.last_seen)}`))))) : null,
    ...active.map((u, i) => unitCard(u, data, i === 0)),
    active.length ? null : empty("No activity in this period yet. It appears here when students read, ask questions or take quizzes with their class chosen."),
  ].filter(Boolean));
  return box;
}

const used = (t) => t.questions || t.quiz_answers || t.exercises;

function unitCard(u, data, open) {
  const rows = u.sections.filter((s) => s.id || used(s));
  return h("details", { class: "card unit-insight", open },
    h("summary", {}, h("strong", { class: "grow" }, `Grade ${u.grade} · ${u.label}`),
      h("span", { class: "muted small" }, `${u.questions} questions · ${percent(u.score)} right`)),
    h("div", { class: "scroll" }, h("table", { class: "table compact" },
      h("thead", {}, h("tr", {}, ["Section", data.signed_in ? "Read by" : null, "Quiz answers right", "Exercises right", "Questions asked", "Not in the book"]
        .filter(Boolean).map((t, i) => h("th", { class: i ? "num" : "" }, t)))),
      h("tbody", {}, rows.map((s) => h("tr", { class: s.weak ? "bad-row" : "" },
        h("td", {}, s.title || "Whole unit", s.weak ? h("span", { class: "chip bad-chip" }, "Weak") : null, s.asked?.length ? askedList(s.asked) : null),
        data.signed_in ? h("td", { class: "num" }, !s.id ? "" : data.students ? share(s.read_by, data.students) : s.read_by ? "✓" : "–") : null,
        h("td", { class: "num" }, s.quiz_answers ? `${percent(s.quiz_percent)} of ${s.quiz_answers}` : "–"),
        h("td", { class: "num" }, s.exercises ? `${percent(s.exercise_percent)} of ${s.exercises}` : "–"),
        h("td", { class: "num" }, s.questions || "–"), h("td", { class: "num" }, s.unanswered || "–")))))));
}

const share = (n, total) => `${n}/${total}`;
const askedList = (asked) => h("ul", { class: "asked" }, asked.map((q) => h("li", {},
  q.count > 1 ? h("strong", {}, `${q.count}× `) : null, q.question, q.answered ? null : h("small", { class: "warn-text" }, " · not in the book"))));

// ---------------------------------------------------------------- one student

/** What to set for one student: the first unit they struggle with, or else one they still practise. */
export async function practiceFor(classId, studentId) {
  const data = await api(`/school/classes/${classId}/mastery`).catch(() => null);
  const cells = data?.students.find((s) => s.id === studentId)?.cells || [];
  const at = ["struggling", "practising"].map((level) => cells.findIndex((c) => c.level === level)).find((i) => i >= 0);
  return { classId, students: [studentId], unitId: at === undefined ? "" : data.units[at].id };
}

export async function renderStudent(studentId) {
  const [year, s] = await Promise.all([currentYear(), api(`/school/students/${studentId}/report?${periodQuery()}`)]);
  const box = h("div", {});
  const refresh = async () => box.replaceWith(await renderStudent(studentId));
  const sections = s.units.flatMap((u) => u.sections.filter((x) => x.id));
  const read = sections.filter((x) => x.read_by).length;
  const active = s.units.filter((u) => used(u) || u.sections.some((x) => x.read_by));
  const answered = s.units.reduce((n, u) => n + u.quiz_answers, 0);
  const right = s.units.reduce((n, u) => n + (u.quiz_percent || 0) * u.quiz_answers / 100, 0);
  box.append(...[
    h("a", { class: "back-link no-print", href: `#/students/${s.class.id}` }, "← Students"),
    pageHead(s.full_name, `${s.class.label} · No. ${s.roster_no}`,
      can("units.manage") ? practiceButton(() => practiceFor(s.class.id, studentId), "Set practice", "btn primary no-print") : null,
      h("button", { class: "btn no-print", onclick: () => window.print() }, "Print")),
    periodPicker(year, refresh),
    h("div", { class: "stats" }, stat("Sections read", `${read}/${sections.length}`), stat("Quizzes taken", s.quizzes.length),
      stat("Quiz answers right", answered ? percent(100 * right / answered) : "–"), stat("Lab visits", s.visits), stat("Last active", ago(s.last_active))),
    s.quizzes.length ? h("section", { class: "card" }, h("h2", {}, "Quizzes"), h("table", { class: "table compact" },
      h("tbody", {}, s.quizzes.map((q) => h("tr", {}, h("td", {}, q.unit?.label || "–"), h("td", { class: "num" }, `${q.score}/${q.total}`),
        h("td", { class: "muted small right" }, when(q.at))))))) : null,
    ...active.map((u, i) => unitCard(u, { signed_in: true, students: 0 }, i === 0)),
    active.length ? null : empty("No activity in this period yet."),
  ].filter(Boolean));
  return box;
}

export const stat = (label, value) => h("div", { class: "card stat" }, h("strong", {}, value), h("span", { class: "muted small" }, label));

// ---------------------------------------------------------------- live class

export async function renderLive(classId) {
  const classes = await myClasses();
  if (!classes.length) return h("div", {}, pageHead("Live class"), empty("There are no classes for you yet."));
  const section = pickClass(classes, classId);
  const body = h("div", {});
  const draw = async () => {
    const [d, progress] = await Promise.all([api(`/school/classes/${section.id}/live`), api(`/school/classes/${section.id}/progress`)]);
    const work = progress.assignments.slice(0, 4);
    const status = new Map(progress.students.map((s) => [s.id ?? s.student_id, s.work]));
    const here = d.students.filter((s) => s.here_now).length, came = d.students.filter((s) => s.since).length;
    body.replaceChildren(
      h("div", { class: "stats" }, ...(d.signed_in ? [stat("Working now", here), stat("Signed in today", `${came}/${d.students.length}`)] : []),
        stat("Questions today", d.today.questions), stat("Quizzes today", d.today.quizzes), stat("Exercises today", d.today.exercises)),
      d.signed_in ? h("section", { class: "card flush" }, h("div", { class: "scroll" }, h("table", { class: "table compact live" },
        h("thead", {}, h("tr", {}, h("th", {}, "Student"), h("th", {}, "Now"), work.map((a) => h("th", { class: "num", title: a.title }, a.title)))),
        h("tbody", {}, d.students.map((s) => h("tr", {},
          h("td", {}, `${s.roster_no}. ${s.full_name}`),
          h("td", {}, h("span", { class: `chip ${s.here_now ? "good" : ""}` }, s.here_now ? "Working" : s.since ? "Was here today" : "Not signed in")),
          work.map((a) => { const w = status.get(s.id)?.[a.id]; return h("td", { class: `num ${w?.done ? "cell-done" : "cell-open"}` }, workMark(w, a)); })))))))
        : empty("Students use the app without signing in, so only the class totals are shown."));
  };
  await draw();
  const timer = setInterval(() => { if (body.isConnected) draw().catch(() => {}); else clearInterval(timer); }, 10000);
  return h("div", {}, pageHead("Live class", `${section.label} · updates every 10 seconds`, h("a", { class: "btn", href: `#/insights/${section.id}` }, "Insights")),
    classTabs(classes, section.id, "live"), body);
}
