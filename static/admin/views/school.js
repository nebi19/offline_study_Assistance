import { api, session } from "../api.js";
import { busy, field, formData, h, input, pageHead, select, toast } from "../ui.js";
import { SCHOOL_TYPES } from "./auth.js";

export async function renderSchool() {
  const s = await api("/school");
  const consent = h("label", { class: "check consent", hidden: s.settings.student_mode === "signed_in" },
    h("input", { type: "checkbox", name: "guardian_consent_confirmed" }),
    h("span", {}, "The school has guardians' consent to keep students' names and progress on this computer."));
  const mode = select("student_mode", [
    ["anonymous", "Students only choose their class (no names kept)"],
    ["signed_in", "Students sign in with a PIN card (progress per student)"],
  ], s.settings.student_mode, { onchange: (e) => { consent.hidden = e.target.value !== "signed_in" || s.settings.student_mode === "signed_in"; } });

  const own = h("label", { class: "check" },
    h("input", { type: "checkbox", name: "tutoring_own_students", checked: s.settings.tutoring_own_students, disabled: !s.settings.tutoring_allowed }),
    h("span", {}, "Teachers may also take students from the classes they teach"));
  const form = h("form", { class: "card", onsubmit: (e) => {
    e.preventDefault();
    const d = formData(form);
    d.retention_years = Number(d.retention_years);
    busy(form.querySelector("button[type=submit]"), async () => {
      session.school = await api("/school", { method: "PATCH", body: d });
      document.getElementById("schoolName").textContent = session.school.name_en;
      toast("Saved");
    });
  } },
  h("fieldset", {}, h("legend", {}, "School profile"),
    h("div", { class: "grid2" },
      field("School name (English)", input("name_en", { value: s.name_en, required: true })),
      field("School name (Amharic)", input("name_am", { value: s.name_am, lang: "am" })),
      field("Type", select("school_type", SCHOOL_TYPES, s.school_type)),
      field("Ministry school ID", input("national_id", { value: s.national_id })),
      field("Region", input("region", { value: s.region })),
      field("Zone / sub-city", input("zone", { value: s.zone })),
      field("Woreda", input("woreda", { value: s.woreda })),
      field("Phone", input("phone", { value: s.phone, type: "tel" })))),
  h("fieldset", {}, h("legend", {}, "Students and privacy"),
    field("How students use the app", mode,
      "With PIN cards each student's progress is saved and teachers see who has done the work."),
    consent,
    h("label", { class: "check" },
      h("input", { type: "checkbox", name: "show_question_text", checked: s.settings.show_question_text }),
      h("span", {}, "Teachers may read the questions students typed (not linked to names)")),
    field("Keep learning records for", select("retention_years",
      [1, 2, 3, 5, 10].map((n) => [n, `${n} year${n > 1 ? "s" : ""}`]), s.settings.retention_years))),
  h("fieldset", {}, h("legend", {}, "Question bank"),
    h("label", { class: "check" },
      h("input", { type: "checkbox", name: "teachers_approve_questions", checked: s.settings.teachers_approve_questions }),
      h("span", {}, "Teachers may approve questions")),
    h("p", { class: "muted small" }, "Otherwise only an academic lead approves them. Students only get approved questions in the quizzes a teacher sets.")),
  h("fieldset", {}, h("legend", {}, "Tutoring groups"),
    h("label", { class: "check" },
      h("input", { type: "checkbox", name: "tutoring_allowed", checked: s.settings.tutoring_allowed,
        onchange: (e) => { own.querySelector("input").disabled = !e.target.checked; } }),
      h("span", {}, "Teachers may run their own tutoring groups (extra lessons, revision, students from outside the school)")),
    own,
    h("p", { class: "muted small" }, "A group is private to its teacher. It never appears in marks, report cards or the school's lists. ",
      "You see below which groups exist and how many students they have.")),
  h("div", { class: "actions" }, h("button", { class: "btn primary", type: "submit" }, "Save")));
  return h("div", {}, pageHead("School settings", "The school's details and how students use the app."), form,
    s.settings.tutoring_allowed ? await groupsCard() : null);
}

/** Which tutoring groups exist: tutor, size and guests. Not who is in them or what they do. */
async function groupsCard() {
  const { groups } = await api("/school/tutoring-groups/all");
  return h("section", { class: "card" }, h("h2", {}, "Tutoring groups this year"),
    groups.length ? h("table", { class: "table compact" },
      h("thead", {}, h("tr", {}, h("th", {}, "Group"), h("th", {}, "Grade"), h("th", {}, "Teacher"), h("th", {}, "Students"), h("th", {}, "From outside the school"))),
      h("tbody", {}, groups.map((g) => h("tr", {}, h("td", {}, g.title), h("td", {}, g.grade), h("td", {}, g.tutor),
        h("td", {}, String(g.members)), h("td", {}, String(g.guests))))))
      : h("p", { class: "muted" }, "No teacher has started a group yet."));
}
