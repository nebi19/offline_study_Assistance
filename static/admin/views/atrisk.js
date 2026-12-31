// Students at risk: who is missing school, failing, or has stopped practising,
// with the reason in plain words and the guardian's phone to follow up.

import { api, can } from "../api.js";
import { empty, h, pageHead } from "../ui.js";
import { practiceFor } from "./insights.js";
import { practiceButton } from "./practice.js";
import { myClasses, recall, remember } from "./shared.js";

const SIGN = { attendance: "Attendance", marks: "Marks", practice: "Practice" };

export async function renderAtRisk(classId) {
  const classes = await myClasses();
  const school = can("overview.view");
  if (!classes.length) return h("div", {}, pageHead("Students at risk"), empty("There are no classes for you yet."));
  const wanted = classId || recall("riskClass") || (school ? "all" : classes[0].id);
  const current = wanted === "all" && school ? "all" : (classes.find((c) => c.id === wanted) || classes[0]).id;
  remember("riskClass", current);
  const r = await api(`/school/at-risk${current === "all" ? "" : `?class_id=${current}`}`);
  const mine = new Set(can("units.manage") ? classes.map((c) => c.id) : []);     // where this person may set work
  const tabs = h("nav", { class: "class-tabs no-print", "aria-label": "Classes" },
    school ? h("a", { href: "#/atrisk/all", class: current === "all" ? "active" : "" }, "All classes") : null,
    classes.map((c) => h("a", { href: `#/atrisk/${c.id}`, class: c.id === current ? "active" : "" }, c.label)));
  const label = current === "all" ? "Whole school" : classes.find((c) => c.id === current).label;
  const head = pageHead("Students at risk", `${label}${r.term ? ` · ${r.term.name}` : ""}`,
    h("button", { class: "btn no-print", onclick: () => window.print() }, "Print"));
  const explain = h("p", { class: "muted small" },
    "A student is listed for missing 10% of school days or more (from the attendance register), for being below 50% in a subject ",
    "(once 30% of its marks are in), or, where students sign in, for not practising in the app for 3 weeks together with one of the others. ",
    "The list helps only when someone follows up: a talk with the student, a call to the family, extra practice.");
  if (!r.at_risk.length) return h("div", {}, head, tabs, empty(`No student in ${r.students ? `these ${r.students} students` : "this list"} shows a warning sign right now.`), explain);
  return h("div", {}, head, tabs,
    h("p", {}, h("strong", {}, `${r.at_risk.length} of ${r.students} students`), " need someone to step in."),
    h("section", { class: "card flush" }, h("div", { class: "scroll" }, h("table", { class: "table compact risk-table" },
      h("thead", {}, h("tr", {}, current === "all" ? h("th", {}, "Class") : null, h("th", {}, "Student"), h("th", {}, "Why"), h("th", {}, "Guardian"), mine.size ? h("th", { class: "no-print" }, "") : null)),
      h("tbody", {}, r.at_risk.map((x) => h("tr", {},
        current === "all" ? h("td", {}, x.class.label) : null,
        h("td", {}, can("insights.view") ? h("a", { class: "name-link", href: `#/student/${x.student_id}` }, `${x.roster_no}. ${x.full_name}`) : `${x.roster_no}. ${x.full_name}`),
        h("td", {}, h("ul", { class: "risk-reasons" }, x.reasons.map((why) => h("li", {},
          h("span", { class: `chip ${why.level === "high" ? "bad" : "warn"}` }, SIGN[why.sign]), " ", why.text)))),
        h("td", {}, x.guardian_phone ? h("a", { class: "link", href: `tel:${x.guardian_phone}` }, x.guardian_phone) : h("span", { class: "muted" }, "–"),
          x.guardian_name ? h("div", { class: "muted small" }, x.guardian_name) : null),
        mine.size ? h("td", { class: "no-print" }, mine.has(x.class.id) ? practiceButton(() => practiceFor(x.class.id, x.student_id)) : null) : null)))))),
    explain);
}
