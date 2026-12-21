import { api, session } from "../api.js";
import { busy, confirmDialog, h, pageHead } from "../ui.js";

// Sign-in cards, 8 per A4 page. PINs exist only in this page: the server keeps hashes.
export async function renderCards(classId) {
  const { class: section, students } = await api(`/school/classes/${classId}/students`);
  const sheet = h("div", { class: "cards-sheet" });
  const school = session.school?.name_en || "";
  const url = `${location.host}/`;

  const issue = (button) => busy(button, async () => {
    const already = students.some((s) => s.has_pin);
    if (already && !(await confirmDialog("New cards replace the old ones: old PINs stop working. Continue?", "Make new cards"))) return;
    const { cards } = await api(`/school/classes/${classId}/pins`, { method: "POST" });
    sheet.replaceChildren(...cards.map((c) => h("article", { class: "pin-card" },
      h("header", {}, h("span", {}, school), h("strong", {}, section.label)),
      h("p", { class: "pin-name" }, c.full_name),
      h("p", { class: "pin-no" }, `Roster no. ${c.roster_no}`),
      h("p", { class: "pin" }, h("small", {}, "PIN"), h("span", {}, c.pin)),
      h("footer", {}, `Open ${url} → choose ${section.label} → your name → PIN`))));
    printBtn.hidden = false;
    note.textContent = "Print now: these PINs are not shown again. Cut along the lines and give each student their card.";
  });

  const printBtn = h("button", { class: "btn primary", hidden: true, onclick: () => window.print() }, "Print");
  const note = h("p", { class: "muted" }, students.length
    ? `Makes a new 4-digit PIN for each of the ${students.length} students in ${section.label}.`
    : "This class has no students yet.");
  return h("div", {},
    h("div", { class: "no-print" },
      h("a", { class: "back-link", href: `#/students/${classId}` }, "← Students"),
      pageHead(`Sign-in cards · ${section.label}`, "", h("button", { class: "btn", disabled: !students.length, onclick: (e) => issue(e.target) }, "Make cards"), printBtn),
      note),
    sheet);
}
