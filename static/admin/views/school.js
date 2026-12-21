import { api, session } from "../api.js";
import { busy, field, formData, h, input, pageHead, select, toast } from "../ui.js";

export async function renderSchool() {
  const s = await api("/school");
  const consent = h("label", { class: "check consent", hidden: s.settings.student_mode === "signed_in" },
    h("input", { type: "checkbox", name: "guardian_consent_confirmed" }),
    h("span", {}, "The school has guardians' consent to keep students' names and progress on this computer."));
  const mode = select("student_mode", [
    ["anonymous", "Students only choose their class (no names kept)"],
    ["signed_in", "Students sign in with a PIN card (progress per student)"],
  ], s.settings.student_mode, { onchange: (e) => { consent.hidden = e.target.value !== "signed_in" || s.settings.student_mode === "signed_in"; } });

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
      field("Type", select("school_type", [["government", "Government"], ["private", "Private"],
        ["faith_based", "Faith-based"], ["community", "Community"]], s.school_type)),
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
  h("div", { class: "actions" }, h("button", { class: "btn primary", type: "submit" }, "Save")));
  return h("div", {}, pageHead("School settings", "The school's details and how students use the app."), form);
}
