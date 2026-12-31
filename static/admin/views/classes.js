import { api } from "../api.js";
import { busy, empty, field, formData, h, input, pageHead, select, toast } from "../ui.js";
import { currentYear } from "./shared.js";

const GRADES = ["KG1", "KG2", "KG3", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12"];

export async function renderClasses() {
  const year = await currentYear();
  if (!year) return h("div", {}, pageHead("Classes & subjects"), empty("Create the academic year first.", h("a", { class: "btn primary", href: "#/years" }, "Academic years")));
  const [{ classes }, { subjects }, { staff }] = await Promise.all([
    api(`/school/classes?year_id=${year.id}`), api("/school/subjects"), api("/school/staff").catch(() => ({ staff: [] })),
  ]);
  const box = h("div", {});
  const refresh = async () => box.replaceWith(await renderClasses());
  const teachers = staff.filter((s) => s.active && s.roles.some((r) => ["homeroom", "teacher", "academic_lead"].includes(r)));
  const homeroomOptions = [["", "— none —"], ...teachers.map((t) => [t.id, t.full_name])];
  const name = (id) => staff.find((s) => s.id === id)?.full_name || "";

  const classForm = h("form", { class: "inline-form", onsubmit: (e) => {
    e.preventDefault();
    const d = formData(classForm);
    busy(classForm.querySelector("button"), async () => {
      await api("/school/classes", { method: "POST", body: { academic_year_id: year.id, grade: d.grade, name: d.name, homeroom_staff_id: d.homeroom || null } });
      toast(`Class ${d.grade}${d.name.toUpperCase()} created`);
      await refresh();
    });
  } },
  field("Grade", select("grade", GRADES.map((g) => [g, g]), "7")),
  field("Section", input("name", { required: true, maxlength: 4, placeholder: "A", size: 4 })),
  field("Homeroom teacher", select("homeroom", homeroomOptions, "")),
  h("button", { class: "btn primary", type: "submit" }, "Add class"));

  const table = classes.length ? h("table", { class: "table" },
    h("thead", {}, h("tr", {}, h("th", {}, "Class"), h("th", {}, "Homeroom teacher"), h("th", {}, ""))),
    h("tbody", {}, classes.map((c) => h("tr", {},
      h("td", {}, h("strong", {}, c.label)),
      h("td", {}, select("", homeroomOptions, c.homeroom_staff_id || "", { "aria-label": `Homeroom teacher of ${c.label}`,
        onchange: (e) => busy(e.target, async () => {
          await api(`/school/classes/${c.id}/homeroom`, { method: "PUT", body: { staff_id: e.target.value || null } });
          toast(e.target.value ? `${name(e.target.value)} is homeroom teacher of ${c.label}` : `${c.label} has no homeroom teacher`);
        }) })),
      h("td", { class: "right" }, h("a", { class: "link", href: `#/students/${c.id}` }, "Students")))))) : h("p", { class: "muted" }, "No classes yet.");

  const subjectForm = h("form", { class: "inline-form", onsubmit: (e) => {
    e.preventDefault();
    const d = formData(subjectForm);
    busy(subjectForm.querySelector("button"), async () => {
      await api("/school/subjects", { method: "POST", body: { code: d.code, name_en: d.name_en, name_am: d.name_am } });
      toast("Subject added");
      await refresh();
    });
  } },
  field("Code", input("code", { required: true, minlength: 2, maxlength: 12, placeholder: "MATH", size: 8 })),
  field("Name", input("name_en", { required: true, placeholder: "Mathematics" })),
  field("Name (Amharic)", input("name_am", { lang: "am", placeholder: "ሒሳብ" })),
  h("button", { class: "btn primary", type: "submit" }, "Add subject"));

  box.append(
    pageHead("Classes & subjects", `${year.label}. Teachers are assigned to classes on the Staff page.`),
    h("section", { class: "card" }, h("h2", {}, "Classes"), table, classForm),
    h("section", { class: "card" }, h("h2", {}, "Subjects"),
      subjects.length ? h("ul", { class: "chips" }, subjects.map((s) => h("li", { class: "chip" }, `${s.code} · ${s.name_en}${s.name_am ? ` · ${s.name_am}` : ""}`)))
        : h("p", { class: "muted" }, "No subjects yet."),
      subjectForm));
  return box;
}
