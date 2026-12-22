import { api, can } from "../api.js";
import { busy, confirmDialog, empty, field, formDialog, h, input, pageHead, select, toast } from "../ui.js";
import { download, myClasses, recall, remember } from "./shared.js";
import { eraseStudent } from "./system.js";

export async function renderStudents(classId) {
  const classes = await myClasses();
  if (!classes.length) return h("div", {}, pageHead("Students"), empty("There are no classes for you yet."));
  classId = classes.some((c) => c.id === classId) ? classId : (classes.find((c) => c.id === recall("classId"))?.id || classes[0].id);
  remember("classId", classId);
  const section = classes.find((c) => c.id === classId);
  const { students } = await api(`/school/classes/${classId}/students`);
  const manage = can("students.manage");
  const box = h("div", {});
  const refresh = async () => box.replaceWith(await renderStudents(classId));

  const tabs = h("nav", { class: "class-tabs", "aria-label": "Classes" }, classes.map((c) =>
    h("a", { href: `#/students/${c.id}`, class: c.id === classId ? "active" : "" }, c.label)));

  const table = students.length ? h("table", { class: "table" },
    h("thead", {}, h("tr", {}, ["No.", "Name", "Student ID", "Sex", "Guardian", "Phone", "Card", ""].map((t) => h("th", {}, t)))),
    h("tbody", {}, students.map((s) => h("tr", {},
      h("td", { class: "num" }, s.roster_no),
      h("td", {}, can("insights.view") ? h("a", { class: "name-link", href: `#/student/${s.id}` }, s.full_name) : h("strong", {}, s.full_name)),
      h("td", { class: "mono" }, s.login_id),
      h("td", {}, s.sex),
      h("td", {}, s.guardian_name),
      h("td", {}, s.guardian_phone),
      h("td", {}, s.has_password ? h("span", { class: "chip good" }, "Issued") : h("span", { class: "chip" }, "—")),
      h("td", { class: "right" }, h("div", { class: "row-actions" },
        can("students.print_cards") ? h("button", { class: "link", onclick: (e) => busy(e.target, () => newPassword(s)) }, "New password") : null,
        manage ? [
        h("button", { class: "link", onclick: () => edit(s) }, "Edit"),
        classes.length > 1 ? h("button", { class: "link", onclick: () => move(s) }, "Move") : null,
        h("button", { class: "link danger", onclick: (e) => busy(e.target, async () => {
          if (!(await confirmDialog(`Mark ${s.full_name} as left the school? Their history is kept; they disappear from the class list.`, "Mark as left"))) return;
          await api(`/school/students/${s.id}/withdraw`, { method: "POST" });
          toast(`${s.full_name} marked as left`);
          await refresh();
        }) }, "Left"),
        can("school.manage") ? h("button", { class: "link danger", onclick: (e) => busy(e.target, () => eraseStudent(s, refresh)) }, "Delete") : null] : null)))))) : empty(`No students in ${section.label} yet.${manage ? " Import the class list below." : ""}`);

  const dialogForm = (title, fields, onSave) => formDialog(title, fields, async (d) => { await onSave(d); await refresh(); });

  /** One student forgot their password: a temporary one, for them only. They choose their own at the next sign-in. */
  async function newPassword(s) {
    if (s.has_password && !(await confirmDialog(`Give ${s.full_name} a new temporary password? The one they use now stops working.`, "New password"))) return;
    const { cards: [card] } = await api(`/school/classes/${classId}/cards`, { method: "POST", body: { student_ids: [s.id] } });
    const dialog = h("dialog", { class: "dialog" }, h("h2", {}, s.full_name),
      h("p", { class: "muted" }, "Write it down now: it is not shown again. The student chooses their own password when they sign in."),
      h("p", { class: "pin" }, h("small", {}, "Student ID"), h("span", {}, card.login_id)),
      h("p", { class: "pin temp" }, h("small", {}, "Password"), h("span", {}, card.password)),
      h("div", { class: "actions" }, h("button", { class: "btn primary", onclick: () => dialog.close() }, "Done")));
    dialog.addEventListener("close", async () => { dialog.remove(); await refresh(); });
    document.body.append(dialog);
    dialog.showModal();
  }

  const edit = (s) => dialogForm(`Edit ${s.full_name}`, [
    field("Full name", input("full_name", { value: s.full_name, required: true })),
    field("Sex", select("sex", [["", "—"], ["F", "Female"], ["M", "Male"]], s.sex)),
    field("Guardian", input("guardian_name", { value: s.guardian_name })),
    field("Guardian phone", input("guardian_phone", { value: s.guardian_phone, type: "tel" })),
  ], (d) => api(`/school/students/${s.id}`, { method: "PATCH", body: d }).then(() => toast("Saved")));

  const move = (s) => dialogForm(`Move ${s.full_name} to another class`, [
    field("New class", select("class_id", classes.filter((c) => c.id !== classId).map((c) => [c.id, c.label]), "")),
    h("p", { class: "muted" }, "They get the next free roster number there. Their work so far is kept."),
  ], (d) => api(`/school/students/${s.id}/transfer`, { method: "POST", body: d }).then((r) => toast(`Moved; roster number ${r.roster_no}`)));

  box.append(
    pageHead("Students", `${section.label} · ${students.length} student${students.length === 1 ? "" : "s"}`,
      can("data.export") && students.length ? h("button", { class: "btn", onclick: (e) => busy(e.target, () => download(`/school/exports/students.xlsx?class_id=${classId}`)) }, "Excel") : null,
      can("students.print_cards") && students.length ? h("a", { class: "btn", href: `#/cards/${classId}` }, "Print sign-in cards") : null),
    tabs, h("section", { class: "card flush" }, table),
    manage ? importPanel(section, refresh) : null);
  return box;
}

function importPanel(section, refresh) {
  const preview = h("div", {});
  const wholeSchool = can("school.manage");
  let file = null;
  const byColumn = h("input", { type: "checkbox" });

  async function check(commit) {
    if (!file) return;
    const url = `/school/students/import?commit=${commit}` + (byColumn.checked ? "" : `&class_id=${section.id}`);
    const report = await api(url, { method: "POST", body: file, headers: { "Content-Type": "text/csv" } });
    if (report.committed) {
      toast(`Saved: ${report.created} new, ${report.updated} updated`);
      await refresh();
      return;
    }
    renderPreview(report);
  }

  function renderPreview(r) {
    const bad = r.rows.filter((x) => x.errors.length);
    preview.replaceChildren(
      h("p", { class: bad.length ? "error" : "good-text" }, bad.length
        ? `${bad.length} row${bad.length > 1 ? "s" : ""} need fixing. Correct the file and choose it again; nothing was saved.`
        : `Ready: ${r.created} new and ${r.updated} updated students. Nothing is saved until you press Save.`),
      h("div", { class: "scroll" }, h("table", { class: "table compact" },
        h("thead", {}, h("tr", {}, ["Line", "Class", "No.", "Name", "Result"].map((t) => h("th", {}, t)))),
        h("tbody", {}, r.rows.map((x) => h("tr", { class: x.errors.length ? "bad-row" : "" },
          h("td", { class: "num" }, x.line), h("td", {}, x.class_label), h("td", { class: "num" }, x.roster_no ?? ""),
          h("td", {}, x.full_name),
          h("td", {}, x.errors.length ? x.errors.join("; ") : (x.action === "update" ? "Update" : "New"))))))),
      r.ok ? h("div", { class: "actions" },
        h("button", { class: "btn primary", onclick: (e) => busy(e.target, () => check(true)) }, `Save ${r.rows.length} students`)) : null);
  }

  const chooser = h("input", { type: "file", accept: ".csv,text/csv", onchange: (e) => {
    file = e.target.files[0] || null;
    preview.replaceChildren();
    if (file) busy(null, () => check(false));
  } });
  byColumn.addEventListener("change", () => file && busy(null, () => check(false)));

  return h("section", { class: "card" },
    h("h2", {}, "Import a class list"),
    h("ol", { class: "steps" },
      h("li", {}, "Download the ", h("a", { class: "link", href: "/api/school/students/template.csv", download: "" }, "template"),
        " and fill it in Excel: roster number, full name, sex, class, guardian, phone."),
      h("li", {}, "In Excel choose ", h("em", {}, "Save As → CSV UTF-8"), ". Amharic names are fine."),
      h("li", {}, "Choose the file. You will see every row checked before anything is saved.")),
    h("div", { class: "row wrap" }, chooser,
      wholeSchool ? h("label", { class: "check" }, byColumn, h("span", {}, "Several classes in one file (use the class column)")) : null),
    h("p", { class: "muted small" }, `Without that option every row goes into ${section.label}. Importing again updates students with the same roster number.`),
    preview);
}
