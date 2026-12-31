// The daily register: one tap per student, everyone present to start with, and
// totals per term with absence risk (5% / 10% / 15% of school days missed).

import { api, can } from "../api.js";
import { busy, ecLabel, empty, field, h, pageHead, select, toast } from "../ui.js";
import { classTabs, currentYear, download, myClasses, pickClass } from "./shared.js";

const MARKS = [["present", "P", "Present"], ["absent", "A", "Absent"], ["late", "L", "Late"], ["excused", "E", "Excused"]];
const RISK = { ok: ["good", "Fine"], early: ["", "Early sign"], approaching: ["warn", "Close to chronic"], chronic: ["bad", "Chronic"] };

export async function renderAttendance(classId, day, view) {
  const classes = (await myClasses());
  if (!classes.length) return h("div", {}, pageHead("Attendance"), empty("There are no classes for you yet."));
  const section = pickClass(classes, classId);
  const totals = view === "totals" || !can("attendance.take");
  const tabs = h("nav", { class: "att-tabs no-print" },
    can("attendance.take") ? h("a", { href: `#/attendance/${section.id}/${day || "today"}`, class: totals ? "" : "active" }, "Register") : null,
    h("a", { href: `#/attendance/${section.id}/${day || "today"}/totals`, class: totals ? "active" : "" }, "Totals"));
  const body = totals ? await totalsCard(section) : await registerCard(section, day || "today");
  return h("div", {}, pageHead("Attendance", section.label), classTabs(classes, section.id, "attendance"), tabs, body);
}

async function registerCard(section, day) {
  let r;
  try {
    r = await api(`/school/classes/${section.id}/attendance/${day}`);
  } catch (e) {
    return h("div", {}, empty(e.message, h("a", { class: "btn", href: `#/attendance/${section.id}/today` }, "Go to today")));
  }
  if (!r.rows.length) return empty("This class has no students yet.");
  const go = (d) => { location.hash = `#/attendance/${section.id}/${d}`; };
  const state = new Map(r.rows.map((x) => [x.student_id, { mark: x.mark || "present", note: x.note }]));
  const counts = h("span", { class: "muted small" });
  const recount = () => {
    const n = (m) => [...state.values()].filter((s) => s.mark === m).length;
    counts.textContent = `${n("present") + n("late")} present · ${n("absent")} absent · ${n("late")} late · ${n("excused")} excused`;
  };
  const rows = r.rows.map((x) => {
    const s = state.get(x.student_id);
    const note = h("input", { class: "att-note", value: s.note, maxlength: 120, placeholder: "Reason (optional)", "aria-label": `Reason for ${x.full_name}`,
      oninput: (e) => { s.note = e.target.value; } });
    const buttons = MARKS.map(([value, letter, label]) => h("button", {
      type: "button", class: `att-btn ${value}`, title: label, "aria-label": `${label}: ${x.full_name}`, "aria-pressed": String(s.mark === value),
      onclick: () => { s.mark = value; buttons.forEach((b, i) => b.setAttribute("aria-pressed", String(MARKS[i][0] === value))); row.classList.toggle("off", value !== "present"); recount(); },
    }, letter));
    const row = h("tr", { class: s.mark === "present" ? "" : "off" },
      h("td", { class: "num" }, x.roster_no), h("td", {}, x.full_name), h("td", {}, h("div", { class: "att-btns", role: "group" }, buttons)), h("td", {}, note));
    return row;
  });
  recount();
  const save = h("button", { class: "btn primary", onclick: (e) => busy(e.target, async () => {
    const marks = r.rows.map((x) => ({ student_id: x.student_id, ...state.get(x.student_id) }));
    await api(`/school/classes/${section.id}/attendance/${r.day.ec}`, { method: "PUT", body: { marks } });
    toast(r.taken ? "Register corrected" : "Register saved");
    go(r.day.ec);
  }) }, r.taken ? "Save changes" : "Save register");
  const allPresent = h("button", { class: "btn", onclick: () => {
    state.forEach((s) => { s.mark = "present"; });
    rows.forEach((row) => { row.classList.remove("off"); row.querySelectorAll(".att-btn").forEach((b, i) => b.setAttribute("aria-pressed", String(i === 0))); });
    recount();
  } }, "Everyone present");
  return h("div", {},
    h("div", { class: "row wrap att-day" },
      h("button", { class: "btn", disabled: !r.previous, onclick: () => go(r.previous.ec), "aria-label": "Previous school day" }, "◀"),
      h("div", {}, h("strong", {}, `${r.weekday}, ${ecLabel(r.day)}`), " ",
        r.taken ? h("span", { class: "chip good" }, "Taken") : h("span", { class: "chip" }, "Not taken yet")),
      h("button", { class: "btn", disabled: !r.next, onclick: () => go(r.next.ec), "aria-label": "Next school day" }, "▶"),
      h("a", { class: "link", href: `#/attendance/${section.id}/today` }, "Today")),
    h("section", { class: "card flush" },
      h("div", { class: "row wrap pad" }, counts, h("span", { class: "grow" }), allPresent, save),
      h("div", { class: "scroll" }, h("table", { class: "table compact att-table" },
        h("thead", {}, h("tr", {}, h("th", { class: "num" }, "No."), h("th", {}, "Name"), h("th", {}, "Mark"), h("th", {}, "Reason"))),
        h("tbody", {}, rows)))),
    h("p", { class: "muted small" }, "P present · A absent · L late (counts as present) · E excused absence. ",
      `Taken on ${r.recent.length} of the last 4 weeks' school days.`));
}

async function totalsCard(section) {
  const year = await currentYear();
  const terms = year?.terms || [];
  const box = h("div", {});
  const draw = async (termId) => {
    const t = await api(`/school/classes/${section.id}/attendance${termId ? `?term_id=${termId}` : ""}`);
    const flagged = t.rows.filter((x) => x.risk === "approaching" || x.risk === "chronic");
    box.replaceChildren(
      h("div", { class: "row wrap period no-print" },
        field("Period", select("term", [["", "This year so far"], ...terms.map((x) => [x.id, x.name])], termId, { onchange: (e) => busy(e.target, () => draw(e.target.value)) })),
        h("p", { class: "muted small grow" }, `${t.days} school days taken, ${ecLabel(t.from)} to ${ecLabel(t.to)}.`),
        h("button", { class: "btn", onclick: () => window.print() }, "Print"),
        can("data.export") ? h("button", { class: "btn", onclick: (e) => busy(e.target, () => download(`/school/classes/${section.id}/attendance.xlsx${termId ? `?term_id=${termId}` : ""}`)) }, "Excel") : null),
      flagged.length ? h("section", { class: "card notice bad" }, h("h2", {}, "Missing a lot of school"),
        h("p", {}, flagged.map((x) => `${x.full_name} (${x.missed} of ${x.days} days)`).join(", ")),
        h("p", { class: "muted small" }, "Students who miss 10% of school days or more fall behind quickly. A call or visit to the family early helps most.")) : null,
      h("section", { class: "card flush" }, h("div", { class: "scroll" }, h("table", { class: "table compact" },
        h("thead", {}, h("tr", {}, ["No.", "Name", "Days", "Absent", "Excused", "Late", "Missed", ""].map((x, i) => h("th", { class: i && i < 7 ? "num" : "" }, x)))),
        h("tbody", {}, t.rows.map((x) => h("tr", {},
          h("td", { class: "num" }, x.roster_no), h("td", {}, x.full_name), h("td", { class: "num" }, x.days), h("td", { class: "num" }, x.absent),
          h("td", { class: "num" }, x.excused), h("td", { class: "num" }, x.late),
          h("td", { class: "num" }, x.missed_percent === null ? "–" : `${Math.round(x.missed_percent)}%`),
          h("td", {}, x.risk ? h("span", { class: `chip ${RISK[x.risk][0]}` }, RISK[x.risk][1]) : null))))))));
  };
  await draw("");
  return box;
}
