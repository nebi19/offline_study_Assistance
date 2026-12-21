import { api } from "../api.js";
import { h, pageHead, when } from "../ui.js";

export async function renderAudit() {
  const [{ entries }, { staff }, { subjects }, years] = await Promise.all([
    api("/school/audit?limit=200"),
    api("/school/staff").catch(() => ({ staff: [] })),
    api("/school/subjects").catch(() => ({ subjects: [] })),
    api("/school/years").then((r) => r.years).catch(() => []),
  ]);
  const classes = (await Promise.all(years.map((y) => api(`/school/classes?year_id=${y.id}`).then((r) => r.classes).catch(() => [])))).flat();
  const staffName = (id) => staff.find((s) => s.id === id)?.full_name;
  const name = (id) => (id ? staffName(id) || "Former staff" : "System");
  // Show names instead of ids in the details.
  const lookups = {
    staff_id: staffName,
    class_section_id: (id) => classes.find((c) => c.id === id)?.label,
    from_class: (id) => classes.find((c) => c.id === id)?.label,
    to_class: (id) => classes.find((c) => c.id === id)?.label,
    subject_id: (id) => subjects.find((s) => s.id === id)?.code,
  };
  const label = (key) => key.replace(/_section_id$|_id$/, "").replaceAll("_", " ");
  const value = (key, v) => (Array.isArray(v) ? v.join(", ") : v === null ? "school setting" : (lookups[key]?.(v) || v));
  const details = (d) => Object.entries(d || {}).map(([k, v]) => `${label(k)}: ${value(k, v)}`).join(" · ");

  return h("div", {}, pageHead("Activity log", "Who changed what. Kept for the school's own records."),
    h("section", { class: "card flush" }, h("table", { class: "table compact" },
      h("thead", {}, h("tr", {}, ["When", "Who", "What", "Details"].map((t) => h("th", {}, t)))),
      h("tbody", {}, entries.map((e) => h("tr", {},
        h("td", { class: "nowrap" }, when(e.at)), h("td", {}, name(e.actor_staff_id)),
        h("td", {}, e.action.replaceAll("_", " ").replace(".", ": ")),
        h("td", { class: "muted small" }, details(e.details))))))));
}
