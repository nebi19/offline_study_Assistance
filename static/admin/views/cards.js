import { api, session } from "../api.js";
import { busy, confirmDialog, field, h, input, pageHead } from "../ui.js";

// Sign-in cards, 8 per A4 page: each student's ID and a temporary password.
// The passwords exist only in this page (the server keeps hashes); students choose their own at first sign-in.
export async function renderCards(classId) {
  const [{ class: section, students }, { addresses }] = await Promise.all([api(`/school/classes/${classId}/students`), api("/school/addresses")]);
  const sheet = h("div", { class: "cards-sheet" });
  const school = session.school?.name_en || "";
  // Phones and tablets cannot open "localhost": prefer the address used now, or this computer's network address.
  const local = ["localhost", "127.0.0.1"].includes(location.hostname);
  const address = input("address", { value: local ? addresses[0] || "" : location.origin, placeholder: "http://192.168.1.10:8000", type: "url" });

  const issue = (button) => busy(button, async () => {
    const already = students.some((s) => s.has_password);
    if (already && !(await confirmDialog("New cards reset the students' passwords: the passwords they use now stop working. Continue?", "Make new cards"))) return;
    const { cards } = await api(`/school/classes/${classId}/cards`, { method: "POST", body: { address: address.value.trim().replace(/\/+$/, "") } });
    sheet.replaceChildren(...cards.map((c) => h("article", { class: "pin-card" },
      h("header", {}, h("span", {}, school), h("strong", {}, section.label)),
      h("p", { class: "pin-name" }, c.full_name),
      h("p", { class: "pin-no" }, `Roster no. ${c.roster_no}`),
      h("div", { class: "pin-row" }, h("div", {},
        h("p", { class: "pin" }, h("small", {}, "Student ID"), h("span", {}, c.login_id)),
        h("p", { class: "pin temp" }, h("small", {}, "Password"), h("span", {}, c.password))), c.qr ? qrImage(c.qr) : null),
      h("footer", {}, `${c.qr ? "Scan the code, or open " : "Open "}${address.value.replace(/^https?:\/\//, "") || location.host} and sign in. You then choose your own password; this one stops working.`))));
    printBtn.hidden = false;
    note.textContent = "Print now: these passwords are not shown again. Cut along the lines and give each student their card.";
  });

  const printBtn = h("button", { class: "btn primary", hidden: true, onclick: () => window.print() }, "Print");
  const note = h("p", { class: "muted" }, students.length
    ? `Makes a card for each of the ${students.length} students in ${section.label}: their student ID and a new temporary password.`
    : "This class has no students yet.");
  return h("div", {},
    h("div", { class: "no-print" },
      h("a", { class: "back-link", href: `#/students/${classId}` }, "← Students"),
      pageHead(`Sign-in cards · ${section.label}`, "", h("button", { class: "btn", disabled: !students.length, onclick: (e) => issue(e.target) }, "Make cards"), printBtn),
      field("Address in the QR code", address, "Tablets scan the code to sign in. Keep it if students open this address; make new cards if the computer's address changes."),
      note),
    sheet);
}

function qrImage(rows) {
  const ns = "http://www.w3.org/2000/svg", size = rows.length + 8;  // 4 empty modules on each side
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", `0 0 ${size} ${size}`);
  svg.setAttribute("class", "qr");
  svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS(ns, "path");
  path.setAttribute("d", rows.map((row, y) => [...row].map((c, x) => (c === "1" ? `M${x + 4} ${y + 4}h1v1h-1z` : "")).join("")).join(""));
  svg.append(path);
  return svg;
}
