// Data several screens need.

import { api } from "../api.js";
import { h, field, select, ecDateInput } from "../ui.js";

export const ROLES = [
  ["admin", "Administrator", "Runs the school setup, staff and settings"],
  ["academic_lead", "Academic lead", "Sees every class; approves question banks"],
  ["teacher", "Teacher", "Works with the classes they teach"],
  ["homeroom", "Homeroom teacher", "Also manages the students of their class"],
  ["lab_coordinator", "Lab coordinator", "Keeps the lab running; prints sign-in cards"],
];
export const roleName = (r) => ROLES.find(([id]) => id === r)?.[1] || r;

export async function currentYear() {
  const { years } = await api("/school/years");
  return years.find((y) => y.is_current) || null;
}

/** Classes of the current year this staff member works with (all for admins);
 * with ``groups``, their own tutoring groups after them. */
export async function myClasses({ groups = false } = {}) {
  try {
    return (await api(`/school/classes?mine=true${groups ? "&groups=true" : ""}`)).classes;
  } catch (err) {
    if (err.status === 404) return [];
    throw err;
  }
}

export function remember(key, value) {
  try { value ? sessionStorage.setItem(key, value) : sessionStorage.removeItem(key); } catch { /* */ }
}
export function recall(key) {
  try { return sessionStorage.getItem(key) || ""; } catch { return ""; }
}

/** Class buttons at the top of a screen. */
export const classTabs = (classes, current, route) =>
  h("nav", { class: "class-tabs no-print", "aria-label": "Classes" }, h("span", { class: "tabs-label" }, "Class"), classes.map((c) =>
    h("a", { href: `#/${route}/${c.id}`, class: c.id === current ? "active" : "", "aria-current": c.id === current ? "page" : null }, c.label)));

/** The class from the address, the one used last, or the first. */
export function pickClass(classes, wanted) {
  const id = classes.find((c) => c.id === wanted)?.id || classes.find((c) => c.id === recall("classId"))?.id || classes[0].id;
  remember("classId", id);
  return classes.find((c) => c.id === id);
}

/** Fetch a file with the staff token and hand it to the browser to save. Returns its name. */
export async function download(path, options = {}) {
  const res = await api(path, { ...options, raw: true });
  const name = decodeURIComponent(/filename\*=UTF-8''([^;]+)/.exec(res.headers.get("content-disposition") || "")?.[1]
    || /filename="?([^";]+)/.exec(res.headers.get("content-disposition") || "")?.[1] || "download");
  const url = URL.createObjectURL(await res.blob());
  h("a", { href: url, download: name }).click();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
  return name;
}

/** Report period: whole year, a term, or chosen days. Kept while the page is open. */
const period = { term: "", from: "", to: "" };
export function periodQuery() {
  const q = new URLSearchParams();
  if (period.term && period.term !== "days") q.set("term_id", period.term);
  if (period.term === "days") { if (period.from) q.set("from", period.from); if (period.to) q.set("to", period.to); }
  return q.toString();
}
export function periodPicker(year, refresh) {
  const from = ecDateInput("from", period.from, { year: year?.ec_year }), to = ecDateInput("to", period.to, { year: year?.ec_year });
  const days = h("div", { class: "row wrap", hidden: period.term !== "days" }, field("From", from), field("To", to),
    h("button", { class: "btn", onclick: () => {
      period.from = from.querySelector("[name=from]").value;
      period.to = to.querySelector("[name=to]").value;
      refresh();
    } }, "Show"));
  const pick = select("period", [["", "All time"], ...(year?.terms || []).map((t) => [t.id, t.name]), ["days", "Choose days"]], period.term,
    { onchange: (e) => { period.term = e.target.value; days.hidden = period.term !== "days"; if (period.term !== "days") refresh(); } });
  return h("div", { class: "row wrap period no-print" }, field("Period", pick), days);
}

export const percent = (v) => (v === null || v === undefined ? "–" : `${Math.round(v)}%`);
export function ago(ts) {
  if (!ts) return "Never";
  const days = Math.floor((Date.now() / 1000 - ts) / 86400);
  return days < 1 ? "Today" : days === 1 ? "Yesterday" : `${days} days ago`;
}

/** How far a student is with one piece of work, for a table cell. */
export function workMark(st, assignment) {
  if (st?.done) return st.total ? `${st.best_score}/${st.total}` : "✓";
  return st?.tried ? `${st.tried} of ${assignment.exercise_count}` : "–";
}

/** Print only ``pages`` (A4, ``orientation``), then put the screen back. */
export function printPages(pages, orientation = "portrait") {
  const style = h("style", {}, `@page { size: A4 ${orientation}; margin: 12mm; }`);
  document.head.append(style);
  document.body.append(pages);
  document.body.classList.add("printing-pages");
  const done = () => { pages.remove(); style.remove(); document.body.classList.remove("printing-pages"); };
  window.addEventListener("afterprint", done, { once: true });
  window.print();
}
