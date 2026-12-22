import { api, session } from "../api.js";
import { tr } from "../i18n.js";
import { busy, field, formData, h, input, select } from "../ui.js";

export const SCHOOL_TYPES = [["government", "Government"], ["private", "Private"], ["faith_based", "Faith-based"],
  ["community", "Community"], ["tutor", "Private tutor or study group"]];

export function renderLogin(done) {
  const error = h("p", { class: "error", role: "alert" });
  const form = h("form", { class: "card narrow", onsubmit: (e) => {
    e.preventDefault();
    error.textContent = "";
    busy(form.querySelector("button"), async () => {
      try {
        const res = await api("/login", { method: "POST", body: formData(form) });
        if (res.kind === "student") {   // the same sign-in serves students: off to their page
          try { sessionStorage.setItem("studentToken", res.token); } catch { /* private mode */ }
          location.href = "/";
          return;
        }
        session.token = res.token;
        session.me = res.staff;
        await done();
      } catch (err) {
        error.textContent = err.message;
      }
    });
  } },
  h("h1", {}, "Sign in"),
  h("p", { class: "muted" }, "Staff: your username. Students: the student ID on your card."),
  field("Username or student ID", input("username", { autocomplete: "username", required: true, autofocus: true })),
  field("Password", input("password", { type: "password", autocomplete: "current-password", required: true })),
  error,
  h("button", { class: "btn primary big", type: "submit" }, "Sign in"),
  h("p", { class: "muted small" }, "Forgot your password? Staff: ask the school administrator. Students: ask your teacher for a new card."));
  return h("div", { class: "center" }, form, h("a", { class: "link", href: "/" }, "← Back to the student page"));
}

export function renderPasswordChange(done) {
  const error = h("p", { class: "error", role: "alert" });
  const form = h("form", { class: "card narrow", onsubmit: (e) => {
    e.preventDefault();
    const data = formData(form);
    if (data.new_password !== data.repeat) { error.textContent = "The new passwords are not the same."; return; }
    busy(form.querySelector("button"), async () => {
      try {
        await api("/auth/password", { method: "POST", body: { current_password: data.current_password, new_password: data.new_password } });
        // Changing the password ends every session, this one included.
        const res = await api("/auth/login", { method: "POST", body: { username: session.me.username, password: data.new_password } });
        session.token = res.token;
        session.me = res.staff;
        await done();
      } catch (err) {
        error.textContent = err.message;
      }
    });
  } },
  h("h1", {}, "Choose your own password"),
  h("p", { class: "muted" }, "You signed in with a temporary password. Choose one only you know (at least 8 characters)."),
  field("Temporary password", input("current_password", { type: "password", autocomplete: "current-password", required: true })),
  field("New password", input("new_password", { type: "password", autocomplete: "new-password", minlength: 8, required: true })),
  field("New password again", input("repeat", { type: "password", autocomplete: "new-password", minlength: 8, required: true })),
  error,
  h("button", { class: "btn primary big", type: "submit" }, "Save password"));
  return h("div", { class: "center" }, form);
}

export function renderSetup(done) {
  const error = h("p", { class: "error", role: "alert" });
  // A school, or a private tutor / study group: same app, fewer details for a tutor.
  const title = h("h1", {}, "Set up your school");
  const intro = h("p", { class: "muted" });
  const legend = h("legend", {}, "School");
  const nameLabel = h("span", { class: "label" }, "School name (English)");
  const nameEn = h("label", { class: "field" }, nameLabel, input("name_en", { required: true, minlength: 2 }));
  const typeSelect = select("school_type", SCHOOL_TYPES.filter(([v]) => v !== "tutor"), "government");
  const typeField = field("Type", typeSelect);
  const schoolOnly = [
    field("Ministry school ID", input("national_id"), "If the school has one"),
    field("Region", input("region")), field("Zone / sub-city", input("zone")), field("Woreda", input("woreda"))];
  const choose = (tutor) => {
    title.textContent = tr(tutor ? "Set up your tutoring" : "Set up your school");
    intro.textContent = tr(tutor
      ? "This runs once. Create your classes and students afterwards; they use the app on this computer's network (for example your laptop's Wi-Fi hotspot). Nothing is shared with any school."
      : "This runs once. You become the school administrator and can add teachers afterwards.");
    legend.textContent = tr(tutor ? "Your tutoring" : "School");
    nameLabel.textContent = tr(tutor ? "Name of your class or group (English)" : "School name (English)");
    nameEn.querySelector("input").placeholder = tutor ? "e.g. Hana's maths class" : "";
    typeField.hidden = tutor;
    schoolOnly.forEach((f) => { f.hidden = tutor; f.querySelectorAll("input").forEach((i) => { if (tutor) i.value = ""; }); });
    form.querySelector("button[type=submit]").textContent = tr(tutor ? "Start" : "Create school");
  };
  const kind = h("div", { class: "setup-kind", role: "radiogroup", "aria-label": "Who is this for" },
    ...[["school", "A school", "Director, teachers and classes"], ["tutor", "A private tutor or study group", "One teacher with their own students"]]
      .map(([v, label, hint], i) => h("label", { class: "setup-option" },
        h("input", { type: "radio", name: "kind", value: v, checked: i === 0, onchange: () => choose(v === "tutor") }),
        h("span", {}, h("strong", {}, label), h("small", { class: "muted" }, hint)))));
  const form = h("form", { class: "card wide", onsubmit: (e) => {
    e.preventDefault();
    const d = formData(form);
    if (d.password !== d.repeat) { error.textContent = "The passwords are not the same."; return; }
    error.textContent = "";
    busy(form.querySelector("button[type=submit]"), async () => {
      try {
        const res = await api("/setup", {
          method: "POST",
          headers: { "X-Setup-Code": d.setup_code },
          body: {
            school: { name_en: d.name_en, name_am: d.name_am, school_type: d.kind === "tutor" ? "tutor" : d.school_type, region: d.region,
              zone: d.zone, woreda: d.woreda, phone: d.phone, national_id: d.national_id },
            admin: { full_name: d.full_name, username: d.username, password: d.password },
          },
        });
        session.token = res.token;
        session.me = res.staff;
        location.hash = "#/overview";
        await done();
      } catch (err) {
        error.textContent = err.message;
      }
    });
  } },
  title, intro,
  field("Setup code", input("setup_code", { required: true, autocomplete: "off", spellcheck: "false", placeholder: "XXXX-XXXX-XXXX", class: "setup-code" }),
    "The server shows this one-time code when it starts (in its window and in setup-code.txt in the data folder). It keeps strangers from making themselves the administrator."),
  kind,
  h("fieldset", {}, legend,
    h("div", { class: "grid2" },
      nameEn, field("Name (Amharic)", input("name_am", { lang: "am" })),
      typeField, ...schoolOnly,
      field("Phone", input("phone", { type: "tel" })))),
  h("fieldset", {}, h("legend", {}, "Your account (administrator)"),
    h("div", { class: "grid2" },
      field("Full name", input("full_name", { required: true, minlength: 2, autocomplete: "name" })),
      field("Username", input("username", { required: true, minlength: 3, autocomplete: "username" }), "Letters, numbers, . _ -"),
      field("Password", input("password", { type: "password", required: true, minlength: 8, autocomplete: "new-password" })),
      field("Password again", input("repeat", { type: "password", required: true, minlength: 8, autocomplete: "new-password" })))),
  error,
  h("button", { class: "btn primary big", type: "submit" }, "Create school"));
  choose(false);
  const backup = h("input", { type: "file", accept: ".db", "aria-label": "Backup file" });
  const restore = h("details", { class: "card wide" }, h("summary", {}, "New computer? Bring your school back from a backup"),
    h("p", { class: "muted small" }, "Choose the backup file on your USB stick (study-assistant-backups folder). Everything returns, including staff accounts."),
    h("div", { class: "row wrap" }, backup, h("button", { class: "btn", type: "button", onclick: (e) => busy(e.target, async () => {
      if (!backup.files[0]) throw new Error("Choose the backup file first");
      if (!form.elements.setup_code.value) throw new Error(tr("Type the setup code above first"));
      await api("/system/restore-first", { method: "POST", body: backup.files[0], headers: { "X-Setup-Code": form.elements.setup_code.value } });
      location.reload();
    }) }, "Restore")));
  return h("div", { class: "center" }, form, restore);
}
