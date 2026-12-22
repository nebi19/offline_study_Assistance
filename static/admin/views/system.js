// For the lab coordinator: is everything working, and is the school's data safe?

import { api, can, session } from "../api.js";
import { busy, confirmDialog, h, pageHead, select, toast, when } from "../ui.js";
import { ago, currentYear, download, periodPicker, periodQuery } from "./shared.js";

const KIND = { daily: "Daily", manual: "Made by hand", "before-restore": "Before a restore", "before-upgrade": "Before an update" };
const size = (n) => (n > 1e6 ? `${(n / 1e6).toFixed(1)} MB` : `${Math.ceil(n / 1000)} kB`);
const WARN = "Everything entered after this backup was made will be replaced, and everyone signs in again. A backup of the present data is made first, so you can go back.";

export async function renderSystem() {
  const [{ items }, { backups, drives, last_usb_copy: copied }] = await Promise.all([api("/system/health"), api("/system/backups")]);
  const box = h("div", {});
  const refresh = async () => box.replaceWith(await renderSystem());
  const worst = items.some((i) => i.state === "bad") ? "bad" : items.some((i) => i.state === "warn") ? "warn" : "ok";
  const afterRestore = (school) => { session.token = ""; toast(`${school} was restored. Sign in again.`); setTimeout(() => location.reload(), 1500); };

  const drive = select("drive", drives.map((d) => [d.path, `${d.name} (${size(d.free)} free)`]), "", { "aria-label": "USB drive" });
  const usb = h("section", { class: "card" }, h("h2", {}, "Copy to a USB stick"),
    h("p", { class: "muted small" }, `Do this every week. Last copy: ${ago(copied)}.`),
    h("ol", { class: "steps" }, h("li", {}, "Put a USB stick into the lab computer."), h("li", {}, "Press “Look for USB sticks”."), h("li", {}, "Press “Copy”, wait for the message, then remove the stick."),
      h("li", {}, "Keep the stick locked away: it holds students' names and marks.")),
    h("div", { class: "row wrap" }, h("button", { class: "btn", onclick: (e) => busy(e.target, refresh) }, "Look for USB sticks"),
      drives.length ? drive : h("span", { class: "muted" }, "No USB stick found."),
      drives.length ? h("button", { class: "btn primary", onclick: (e) => busy(e.target, async () => {
        const made = await api("/system/backups", { method: "POST" });
        await api(`/system/backups/${made.name}/usb`, { method: "POST", body: { drive: drive.value } });
        toast("Copied and checked. You can remove the USB stick safely.");
        await refresh();
      }) }, "Copy") : null));

  const list = h("section", { class: "card" }, h("div", { class: "row" }, h("h2", {}, "Backups on this computer"),
    h("button", { class: "btn primary", onclick: (e) => busy(e.target, async () => { await api("/system/backups", { method: "POST" }); toast("Backup made"); await refresh(); }) }, "Back up now")),
    h("p", { class: "muted small" }, "The app makes one every day and keeps two weeks."),
    backups.length ? h("table", { class: "table compact" }, h("tbody", {}, backups.map((b) => h("tr", {},
      h("td", {}, when(b.created_at)), h("td", {}, KIND[b.kind]), h("td", { class: "num" }, size(b.size)),
      h("td", { class: "right" }, h("div", { class: "row-actions" },
        h("button", { class: "link", onclick: (e) => busy(e.target, () => download(`/system/backups/${b.name}/download`)) }, "Download"),
        h("button", { class: "link danger", onclick: (e) => busy(e.target, async () => {
          if (!(await confirmDialog(`Go back to the backup of ${when(b.created_at)}? ${WARN}`, "Restore"))) return;
          afterRestore((await api(`/system/backups/${b.name}/restore`, { method: "POST" })).school);
        }) }, "Restore"))))))) : null);

  box.append(...[
    pageHead("System", { ok: "Everything works.", warn: "Working, with something to do.", bad: "Something needs attention." }[worst]),
    h("section", { class: "health" }, items.map((i) => h("article", { class: `card health-item ${i.state}` },
      h("span", { class: "dot", "aria-hidden": "true" }), h("div", {}, h("strong", {}, i.name), h("p", {}, i.message), i.action ? h("p", { class: "small muted" }, i.action) : null)))),
    list, usb, can("school.manage") ? restoreFile(afterRestore) : null,
  ].filter(Boolean));
  return box;
}

function restoreFile(done) {
  const file = h("input", { type: "file", accept: ".db" });
  return h("section", { class: "card" }, h("h2", {}, "Restore a file from USB"),
    h("p", { class: "muted small" }, "Only use a backup that came from your own school: it also brings its staff accounts."),
    h("div", { class: "row wrap" }, file, h("button", { class: "btn", onclick: (e) => busy(e.target, async () => {
      if (!file.files[0]) throw new Error("Choose the backup file first");
      if (!(await confirmDialog(`Restore ${file.files[0].name}? ${WARN}`, "Restore"))) return;
      done((await api("/system/restore-file", { method: "POST", body: file.files[0] })).school);
    }) }, "Restore")));
}

// ---------------------------------------------------------- data: export, delete

export async function renderData() {
  const [year, former] = await Promise.all([currentYear(), can("school.manage") ? api("/school/students/former") : { students: [] }]);
  const box = h("div", {});
  const refresh = async () => box.replaceWith(await renderData());
  const row = (title, text, path) => h("li", {}, h("div", { class: "grow" }, h("strong", {}, title), h("small", { class: "muted" }, text)),
    h("button", { class: "btn", onclick: (e) => busy(e.target, () => download(path())) }, "Download"));
  box.append(...[
    pageHead("Exports and data", "The data belongs to the school. Files with names must be kept safe."),
    h("section", { class: "card" }, h("h2", {}, "Export"), h("ul", { class: "work-list" },
      row("Class lists (Excel)", "Names, sex and guardian details of your classes, one sheet per class.", () => "/school/exports/students.xlsx"),
      can("overview.view") ? row("Anonymous usage (CSV)", "Counts per grade and unit for the woreda, funders or Power BI. No names, classes or questions.", () => `/school/exports/usage.csv?${periodQuery()}`) : null),
      can("overview.view") ? periodPicker(year, refresh) : null,
      h("p", { class: "muted small" }, "Marks and insights are exported on their own pages with the Excel button.")),
    can("school.manage") ? h("section", { class: "card" }, h("h2", {}, "Students who left"),
      h("p", { class: "muted small" }, "Their records are still kept. Delete them when the family asks, or when the school no longer needs them."),
      former.students.length ? h("ul", { class: "work-list" }, former.students.map((s) => h("li", {}, h("span", { class: "grow" }, s.full_name),
        h("button", { class: "link danger", onclick: (e) => busy(e.target, () => eraseStudent(s, refresh)) }, "Delete all data")))) : h("p", { class: "muted" }, "None.")) : null,
  ].filter(Boolean));
  return box;
}

export async function eraseStudent(s, done) {
  if (!(await confirmDialog(`Delete everything about ${s.full_name}: record, marks, quiz results and questions? This cannot be undone. Older backups still contain it until they are replaced (two weeks), and so do copies on USB sticks.`, "Delete all data"))) return;
  await api(`/school/students/${s.id}`, { method: "DELETE" });
  toast("Deleted");
  await done();
}
