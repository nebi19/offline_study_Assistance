// Tutoring groups: a teacher's own groups next to their school classes.
// Students of this school join with the group's code and their own sign-in card;
// students from outside are added here and get a student ID and temporary password from the teacher.

import { api } from "../api.js";
import { busy, confirmDialog, empty, field, formDialog, h, input, pageHead, select } from "../ui.js";
import { printPages } from "./shared.js";

const GRADES = ["KG1", "KG2", "KG3", ...Array.from({ length: 12 }, (_, i) => String(i + 1))];

export async function renderTutoring(groupId) {
  const r = await api("/school/tutoring-groups");
  if (!r.allowed) {
    return h("div", {}, pageHead("Tutoring groups"),
      empty("Tutoring groups are turned off at this school. The director can turn them on in School settings."));
  }
  if (groupId) return renderGroup(groupId, r);
  const head = pageHead("Tutoring groups", "Your own groups for extra lessons, revision or students from outside the school.",
    h("button", { class: "btn primary", onclick: newGroup }, "New group"));
  if (!r.groups.length) {
    return h("div", {}, head, empty("You have no groups yet. A group gets its own code that students type to join.",
      h("button", { class: "btn primary", onclick: newGroup }, "New group")), howItWorks(r));
  }
  return h("div", {}, head,
    h("div", { class: "group-grid" }, r.groups.map((g) => h("a", { class: "card group-card", href: `#/tutoring/${g.id}` },
      h("strong", {}, g.title),
      h("span", { class: "muted small" }, `Grade ${g.grade} · ${g.members} student${g.members === 1 ? "" : "s"}`),
      h("span", { class: "group-code" }, h("small", { class: "muted" }, "Code"), " ", g.join_code)))),
    howItWorks(r));
}

function howItWorks(r) {
  return h("section", { class: "card muted small" }, h("h2", {}, "How students join"),
    h("ol", {},
      h("li", {}, "Students of this school sign in as usual, choose ", h("strong", {}, "Join a tutoring group"),
        " and type the code."),
      h("li", {}, "For a student from outside the school, open the group and press ", h("strong", {}, "Add a student from outside"),
        ". Give them the card you are shown: they sign in with that student ID and are in the group."),
      h("li", {}, "Set work and run live quizzes for a group from Class work and Live quiz, like for a class.")),
    r.own_students ? null : h("p", {}, "Students from the classes you teach cannot join your groups. The director can change this."),
    h("p", {}, "A group is yours alone. It is not part of marks, report cards or the school's lists."));
}

function newGroup() {
  formDialog("New tutoring group", [
    field("Name", input("title", { required: true, minlength: 2, maxlength: 60, placeholder: "e.g. Saturday maths" })),
    field("Grade", select("grade", GRADES.map((g) => [g, g === "KG1" || g === "KG2" || g === "KG3" ? g : `Grade ${g}`]), "8"),
      "The grade's units open for the group."),
  ], async (d) => {
    const g = await api("/school/tutoring-groups", { method: "POST", body: d });
    location.hash = `#/tutoring/${g.id}`;
  }, "Create");
}

async function renderGroup(groupId) {
  const { group, members } = await api(`/school/tutoring-groups/${groupId}`);
  const refresh = () => window.dispatchEvent(new HashChangeEvent("hashchange"));
  const head = pageHead(group.title, `Grade ${group.grade} · ${members.length} student${members.length === 1 ? "" : "s"}`,
    h("a", { class: "btn", href: `#/learning/${group.id}` }, "Set work"),
    h("button", { class: "btn primary", onclick: () => addGuest(group, refresh) }, "Add a student from outside"));
  const code = h("section", { class: "card code-card" },
    h("div", {}, h("small", { class: "muted" }, "Join code"), h("div", { class: "group-code big" }, group.join_code)),
    h("div", { class: "actions" },
      h("button", { class: "btn", onclick: (e) => busy(e.currentTarget, async () => {
        if (!await confirmDialog("Make a new code? The old one stops working. Students already in the group stay.", "New code")) return;
        await api(`/school/tutoring-groups/${group.id}/code`, { method: "POST" });
        refresh();
      }) }, "New code"),
      h("button", { class: "btn", onclick: () => formDialog("Rename group",
        [field("Name", input("title", { value: group.title, required: true, minlength: 2, maxlength: 60 }))],
        async (d) => { await api(`/school/tutoring-groups/${group.id}`, { method: "PUT", body: d }); refresh(); }) }, "Rename"),
      h("button", { class: "link danger", onclick: (e) => busy(e.currentTarget, async () => {
        if (!await confirmDialog("Delete this group? Its work goes, and students from outside the school who are in no other group are removed.", "Delete")) return;
        await api(`/school/tutoring-groups/${group.id}`, { method: "DELETE" });
        location.hash = "#/tutoring";
      }) }, "Delete")));
  const table = members.length ? h("section", { class: "card flush" }, h("table", { class: "table compact" },
    h("thead", {}, h("tr", {}, h("th", {}, "No."), h("th", {}, "Student"), h("th", {}, "From"), h("th", {}))),
    h("tbody", {}, members.map((m) => h("tr", {},
      h("td", {}, String(m.roster_no)),
      h("td", {}, m.full_name),
      h("td", {}, m.guest ? h("span", { class: "chip" }, "Outside the school") : `Class ${m.school_class}`),
      h("td", { class: "row-actions" },
        m.guest ? h("button", { class: "link", onclick: (e) => busy(e.currentTarget, async () => {
          if (!await confirmDialog(`Give ${m.full_name} a new temporary password? The one they use now stops working.`, "New password")) return;
          showCard(group, await api(`/school/tutoring-groups/${group.id}/members/${m.student_id}/password`, { method: "POST" }));
        }) }, "New password") : null,
        h("button", { class: "link danger", onclick: (e) => busy(e.currentTarget, async () => {
          const what = m.guest ? `Remove ${m.full_name}? Their practice in the app is deleted unless they are in another of your groups.`
            : `Remove ${m.full_name} from the group? They stay in their school class.`;
          if (!await confirmDialog(what, "Remove")) return;
          await api(`/school/tutoring-groups/${group.id}/members/${m.student_id}`, { method: "DELETE" });
          refresh();
        }) }, "Remove")))))))
    : empty("No students yet. Give students of this school the code, or add a student from outside.");
  return h("div", {}, h("p", { class: "no-print" }, h("a", { class: "link", href: "#/tutoring" }, "← All groups")), head, code, table);
}

function addGuest(group, refresh) {
  formDialog("Add a student from outside the school", [
    field("Full name", input("full_name", { required: true, minlength: 2, maxlength: 100 })),
    field("Parent's phone (optional)", input("guardian_phone", { type: "tel", maxlength: 30 })),
    h("p", { class: "muted small" }, "Only you see this student. Add them only with their family's agreement."),
  ], async (d) => {
    showCard(group, await api(`/school/tutoring-groups/${group.id}/guests`, { method: "POST", body: d }));
    refresh();
  }, "Add");
}

/** The temporary password is shown once: print the card or write it down now. */
function showCard(group, p) {
  const card = () => h("div", { class: "pin-card" },
    h("header", {}, h("strong", {}, group.title), h("span", {}, location.host)),
    h("div", { class: "pin-name" }, p.full_name),
    h("div", { class: "pin-no" }, `No. ${p.roster_no}`),
    h("div", { class: "pin" }, h("small", {}, "Student ID"), h("span", {}, p.login_id)),
    h("div", { class: "pin temp" }, h("small", {}, "Password"), h("span", {}, p.password)),
    h("footer", {}, "Sign in with this student ID and password. You then choose your own password; this one stops working."));
  const dialog = h("dialog", { class: "dialog" },
    h("h2", {}, "Sign-in card"), card(),
    h("p", { class: "muted small" }, "This password is shown only now. Print the card or write it down."),
    h("div", { class: "actions" },
      h("button", { class: "btn", onclick: () => printPages(h("div", { class: "cards-sheet" }, card())) }, "Print"),
      h("button", { class: "btn primary", onclick: () => dialog.close() }, "Done")));
  dialog.addEventListener("close", () => dialog.remove());
  document.body.append(dialog);
  dialog.showModal();
}
