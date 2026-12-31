import { api, session } from "../api.js";
import { busy, confirmDialog, field, formData, h, input, pageHead, select, toast } from "../ui.js";
import { ROLES, currentYear, roleName } from "./shared.js";

export async function renderStaff() {
  const year = await currentYear();
  const [{ staff }, { subjects }, classes, { assignments }] = await Promise.all([
    api("/school/staff"), api("/school/subjects"),
    year ? api(`/school/classes?year_id=${year.id}`).then((r) => r.classes) : Promise.resolve([]),
    api("/school/teaching"),
  ]);
  const box = h("div", {});
  const refresh = async () => box.replaceWith(await renderStaff());
  const classLabel = (id) => classes.find((c) => c.id === id)?.label;
  const subjectCode = (id) => subjects.find((s) => s.id === id)?.code || "";

  const roleChecks = (selected = []) => h("div", { class: "role-checks" }, ROLES.map(([id, label, hint]) =>
    h("label", { class: "check" }, h("input", { type: "checkbox", name: "roles", value: id, dataset: { multi: "1" }, checked: selected.includes(id) }),
      h("span", {}, h("strong", {}, label), h("small", { class: "muted" }, hint)))));

  const addForm = h("form", { class: "card", onsubmit: (e) => {
    e.preventDefault();
    const d = formData(addForm);
    if (!d.roles?.length) { toast("Choose at least one role", "bad"); return; }
    busy(addForm.querySelector("button[type=submit]"), async () => {
      await api("/school/staff", { method: "POST", body: d });
      toast(`${d.full_name} added. Give them the username and temporary password; they choose their own when they first sign in.`);
      await refresh();
    });
  } },
  h("h2", {}, "Add a staff member"),
  h("div", { class: "grid3" },
    field("Full name", input("full_name", { required: true, minlength: 2 })),
    field("Username", input("username", { required: true, minlength: 3, autocomplete: "off" })),
    field("Temporary password", input("password", { required: true, minlength: 8, value: tempPassword(), autocomplete: "off" }))),
  roleChecks(["teacher"]),
  h("div", { class: "actions" }, h("button", { class: "btn primary", type: "submit" }, "Add")));

  const rows = staff.map((s) => {
    const mine = assignments.filter((a) => a.staff_id === s.id);
    const teach = year && classes.length && subjects.length ? h("form", { class: "inline-form small", onsubmit: (e) => {
      e.preventDefault();
      const d = formData(e.target);
      busy(e.target.querySelector("button"), async () => {
        await api("/school/teaching", { method: "POST", body: { staff_id: s.id, class_section_id: d.class_id, subject_id: d.subject_id } });
        toast(`${s.full_name} now teaches ${classLabel(d.class_id)}`);
        await refresh();
      });
    } },
    select("class_id", classes.map((c) => [c.id, c.label]), "", { "aria-label": "Class" }),
    select("subject_id", subjects.map((x) => [x.id, x.code]), "", { "aria-label": "Subject" }),
    h("button", { class: "btn", type: "submit" }, "Assign")) : null;

    return h("article", { class: `card staff ${s.active ? "" : "inactive"}` },
      h("div", { class: "row" },
        h("div", {}, h("h3", {}, s.full_name, s.id === session.me.id ? h("span", { class: "chip" }, "You") : null),
          h("p", { class: "muted" }, `@${s.username} · ${s.roles.map(roleName).join(", ")}`,
            s.active ? "" : " · deactivated", s.must_change_password ? " · has not chosen a password yet" : "")),
        h("div", { class: "actions" },
          h("button", { class: "btn", onclick: () => editRoles(s) }, "Roles"),
          h("button", { class: "btn", onclick: (e) => resetPassword(e.target, s) }, "Reset password"),
          s.id !== session.me.id ? h("button", { class: "btn", onclick: (e) => busy(e.target, async () => {
            if (s.active && !(await confirmDialog(`Deactivate ${s.full_name}? They will not be able to sign in.`, "Deactivate"))) return;
            await api(`/school/staff/${s.id}/active`, { method: "PUT", body: { active: !s.active } });
            await refresh();
          }) }, s.active ? "Deactivate" : "Activate") : null)),
      h("div", { class: "teaching" },
        mine.length ? h("ul", { class: "chips" }, mine.map((a) => h("li", { class: "chip" },
          `${classLabel(a.class_section_id) || "old class"} ${subjectCode(a.subject_id)}`,
          h("button", { class: "chip-x", "aria-label": "Remove", onclick: (e) => busy(e.target, async () => {
            await api(`/school/teaching/${a.id}`, { method: "DELETE" });
            await refresh();
          }) }, "×")))) : null,
        teach));
  });

  async function editRoles(s) {
    const form = h("form", { method: "dialog", class: "dialog-form" }, h("h2", {}, `Roles of ${s.full_name}`), roleChecks(s.roles),
      h("div", { class: "actions" },
        h("button", { class: "btn", type: "button", onclick: () => dialog.close() }, "Cancel"),
        h("button", { class: "btn primary", type: "submit" }, "Save")));
    const dialog = h("dialog", { class: "dialog" }, form);
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      const roles = formData(form).roles || [];
      busy(form.querySelector("button[type=submit]"), async () => {
        await api(`/school/staff/${s.id}/roles`, { method: "PUT", body: { roles } });
        dialog.close();
        toast("Roles saved");
        await refresh();
      });
    });
    dialog.addEventListener("close", () => dialog.remove());
    document.body.append(dialog);
    dialog.showModal();
  }

  async function resetPassword(button, s) {
    const password = tempPassword();
    if (!(await confirmDialog(`Give ${s.full_name} the temporary password "${password}"? They will be signed out everywhere and must choose a new one.`, "Reset"))) return;
    await busy(button, async () => {
      await api(`/school/staff/${s.id}/password`, { method: "POST", body: { new_password: password } });
      toast(`Temporary password for ${s.full_name}: ${password}`);
    });
  }

  box.append(pageHead("Staff", "Accounts for the director, teachers and lab coordinator, and which classes each teaches."), ...rows, addForm);
  return box;
}

function tempPassword() {
  // Easy to read aloud: no 0/O or 1/l.
  const chars = "abcdefghjkmnpqrstuvwxyz23456789";
  const bytes = crypto.getRandomValues(new Uint8Array(10));
  return Array.from(bytes, (b) => chars[b % chars.length]).join("");
}
