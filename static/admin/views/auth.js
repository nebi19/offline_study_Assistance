import { api, session } from "../api.js";
import { busy, field, formData, h, input, select } from "../ui.js";

const SCHOOL_TYPES = [["government", "Government"], ["private", "Private"], ["faith_based", "Faith-based"],
  ["community", "Community"]];

export function renderLogin(done) {
  const error = h("p", { class: "error", role: "alert" });
  const form = h("form", { class: "card narrow", onsubmit: (e) => {
    e.preventDefault();
    error.textContent = "";
    busy(form.querySelector("button"), async () => {
      try {
        const res = await api("/auth/login", { method: "POST", body: formData(form) });
        session.token = res.token;
        session.me = res.staff;
        await done();
      } catch (err) {
        error.textContent = err.message;
      }
    });
  } },
  h("h1", {}, "Staff sign-in"),
  h("p", { class: "muted" }, "For the director, teachers and the lab coordinator."),
  field("Username", input("username", { autocomplete: "username", required: true, autofocus: true })),
  field("Password", input("password", { type: "password", autocomplete: "current-password", required: true })),
  error,
  h("button", { class: "btn primary big", type: "submit" }, "Sign in"),
  h("p", { class: "muted small" }, "Forgot your password? Ask the school administrator to reset it."));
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
  const remote = !["localhost", "127.0.0.1", "[::1]"].includes(location.hostname);
  const form = h("form", { class: "card wide", onsubmit: (e) => {
    e.preventDefault();
    const d = formData(form);
    if (d.password !== d.repeat) { error.textContent = "The passwords are not the same."; return; }
    error.textContent = "";
    busy(form.querySelector("button[type=submit]"), async () => {
      try {
        const res = await api("/setup", {
          method: "POST",
          headers: d.pin ? { "X-Teacher-Pin": d.pin } : {},
          body: {
            school: { name_en: d.name_en, name_am: d.name_am, school_type: d.school_type, region: d.region,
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
  h("h1", {}, "Set up your school"),
  h("p", { class: "muted" }, "This runs once. You become the school administrator and can add teachers afterwards."),
  h("fieldset", {}, h("legend", {}, "School"),
    h("div", { class: "grid2" },
      field("School name (English)", input("name_en", { required: true, minlength: 2 })),
      field("School name (Amharic)", input("name_am", { lang: "am" })),
      field("Type", select("school_type", SCHOOL_TYPES, "government")),
      field("Ministry school ID", input("national_id"), "If the school has one"),
      field("Region", input("region")),
      field("Zone / sub-city", input("zone")),
      field("Woreda", input("woreda")),
      field("Phone", input("phone", { type: "tel" })))),
  h("fieldset", {}, h("legend", {}, "Your account (administrator)"),
    h("div", { class: "grid2" },
      field("Full name", input("full_name", { required: true, minlength: 2, autocomplete: "name" })),
      field("Username", input("username", { required: true, minlength: 3, autocomplete: "username" }), "Letters, numbers, . _ -"),
      field("Password", input("password", { type: "password", required: true, minlength: 8, autocomplete: "new-password" })),
      field("Password again", input("repeat", { type: "password", required: true, minlength: 8, autocomplete: "new-password" })))),
  remote ? field("Teacher PIN", input("pin", { type: "password", inputmode: "numeric" }),
    "Setup from another computer needs the TEACHER_PIN. Or run it on the lab computer itself.") : null,
  error,
  h("button", { class: "btn primary big", type: "submit" }, "Create school"));
  const backup = h("input", { type: "file", accept: ".db", "aria-label": "Backup file" });
  const restore = h("details", { class: "card wide" }, h("summary", {}, "New computer? Bring your school back from a backup"),
    h("p", { class: "muted small" }, "Choose the backup file on your USB stick (study-assistant-backups folder). Everything returns, including staff accounts."),
    h("div", { class: "row wrap" }, backup, h("button", { class: "btn", type: "button", onclick: (e) => busy(e.target, async () => {
      if (!backup.files[0]) throw new Error("Choose the backup file first");
      await api("/system/restore-first", { method: "POST", body: backup.files[0], headers: form.elements.pin?.value ? { "X-Teacher-Pin": form.elements.pin.value } : {} });
      location.reload();
    }) }, "Restore")));
  return h("div", { class: "center" }, form, restore);
}
