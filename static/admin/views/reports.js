// Report cards: the homeroom teacher adds conduct and a remark per term, then prints
// one A4 card per student (English and Amharic) from the marks in the gradebook.

import { api, session } from "../api.js";
import { empty, field, h, pageHead, select, toast } from "../ui.js";
import { classTabs, myClasses, pickClass, printPages, recall, remember } from "./shared.js";

const fmt = (n) => (n === null || n === undefined ? "–" : String(Math.round(n * 100) / 100));
const CONDUCT = [["", "–"], ["A", "A"], ["B", "B"], ["C", "C"], ["D", "D"]];

export async function renderReports(classId, termId) {
  const classes = await myClasses();
  if (!classes.length) return h("div", {}, pageHead("Report cards"), empty("There are no classes for you yet."));
  const section = pickClass(classes, classId);
  const r = await api(`/school/classes/${section.id}/report-cards`);
  const head = pageHead("Report cards", `${section.label} · ${r.year.label}`,
    h("a", { class: "btn", href: `#/marks/${section.id}/all` }, "Back to marks"));
  const tabs = classTabs(classes, section.id, "reports");
  if (!r.terms.length) return h("div", {}, head, tabs, empty("No subject has an assessment plan yet, so there are no results to print."));
  if (!r.cards.length) return h("div", {}, head, tabs, empty("This class has no students yet."));
  const term = r.terms.find((t) => t.id === (termId || recall("reportTerm"))) || r.terms[r.terms.length - 1];
  remember("reportTerm", term.id);
  const ti = r.terms.findIndex((t) => t.id === term.id);

  const save = async (card, conduct, remark) => {
    try {
      const saved = await api(`/school/classes/${section.id}/report-cards/${card.student_id}/${term.id}`, { method: "PUT", body: { conduct, remark } });
      Object.assign(card.terms[ti], saved);
      toast("Saved");
    } catch (e) { toast(e.message, "bad"); }
  };
  const rows = r.cards.map((c) => {
    const mine = c.terms[ti];
    const conduct = select("conduct", CONDUCT, mine.conduct, { disabled: term.locked, "aria-label": `Conduct of ${c.full_name}` });
    const remark = h("input", { value: mine.remark, maxlength: 300, disabled: term.locked, placeholder: "e.g. Works hard and helps others",
      "aria-label": `Remark for ${c.full_name}`, class: "remark-input" });
    conduct.onchange = () => save(c, conduct.value, remark.value);
    remark.onchange = () => save(c, conduct.value, remark.value);
    return h("tr", {},
      h("td", { class: "num" }, c.roster_no), h("td", {}, c.full_name),
      h("td", { class: "num" }, fmt(mine.average)), h("td", { class: "num" }, mine.rank ?? "–"),
      h("td", { class: "num" }, c.below_pass ? h("span", { class: "chip bad" }, fmt(c.average)) : fmt(c.average)),
      h("td", { class: "num" }, c.rank ?? "–"),
      h("td", {}, conduct), h("td", {}, remark),
      h("td", { class: "num" }, h("button", { class: "link", onclick: () => printCards(r, [c]) }, "Print")));
  });
  const missing = r.cards.filter((c) => c.average === null).length;
  return h("div", {}, head, tabs,
    h("div", { class: "row wrap period no-print" },
      field("Term for conduct and remarks",
        select("term", r.terms.map((t) => [t.id, t.name]), term.id, { onchange: (e) => { location.hash = `#/reports/${section.id}/${e.target.value}`; } })),
      h("button", { class: "btn primary push", onclick: () => printCards(r, r.cards) }, "Print report cards")),
    missing ? h("p", { class: "card notice" }, `${missing} of ${r.cards.length} students have marks missing, so they have no year average or rank yet. Their cards print with what is there.`) : null,
    term.locked ? h("p", { class: "card notice" }, `${term.name} is closed: conduct and remarks can no longer change.`) : null,
    h("section", { class: "card flush" }, h("div", { class: "scroll" }, h("table", { class: "table compact" },
      h("thead", {}, h("tr", {}, ["No.", "Name", `${term.name} average`, `${term.name} rank`, "Year average", "Year rank", "Conduct", "Remark", ""]
        .map((x, i) => h("th", { class: [0, 2, 3, 4, 5].includes(i) ? "num" : "" }, x)))),
      h("tbody", {}, rows)))),
    h("p", { class: "muted small" }, "Averages count every subject with an assessment plan; a year average needs all terms. ",
      "The card layout is a general one: check it against the format your school or woreda uses."));
}

function printCards(r, cards) {
  const school = session.school || {};
  const terms = r.terms;
  const cell = (x, cls = "num") => h("td", { class: cls }, x);
  const pages = h("div", { class: "print-pages report-cards" }, cards.map((c) => h("article", { class: "report-card" },
    h("header", {},
      h("p", { class: "rc-school" }, school.name_en || "", school.name_am ? h("span", {}, school.name_am) : null),
      h("h1", {}, "Student Report Card", h("span", {}, "የተማሪ ውጤት መግለጫ")),
      h("p", { class: "rc-year" }, `Academic year ${r.year.label} · የትምህርት ዘመን`)),
    h("dl", { class: "rc-who" },
      h("dt", {}, "Name · ስም"), h("dd", {}, c.full_name),
      h("dt", {}, "Class · ክፍል"), h("dd", {}, r.class.label),
      h("dt", {}, "Sex · ጾታ"), h("dd", {}, c.sex),
      h("dt", {}, "Roster no. · ተራ ቁጥር"), h("dd", {}, String(c.roster_no ?? "")),
      h("dt", {}, "Homeroom teacher · የክፍል ኃላፊ"), h("dd", {}, r.homeroom || "")),
    h("table", { class: "rc-marks" },
      h("thead", {}, h("tr", {}, h("th", {}, "Subject · ትምህርት"), terms.map((t) => h("th", { class: "num" }, t.name)), h("th", { class: "num" }, "Year · ዓመት"))),
      h("tbody", {},
        r.subjects.map((s) => h("tr", {}, cell(s.name_am ? `${s.name_en} · ${s.name_am}` : s.name_en, ""),
          c.terms.map((t) => cell(fmt(t.totals[s.id]))), cell(fmt(c.subject_averages[s.id])))),
        h("tr", { class: "rc-sum" }, cell("Average · አማካይ", ""), c.terms.map((t) => cell(fmt(t.average))), cell(fmt(c.average))),
        h("tr", { class: "rc-sum" }, cell(`Rank · ደረጃ (of ${r.cards.length})`, ""), c.terms.map((t) => cell(t.rank ?? "–")), cell(c.rank ?? "–")),
        h("tr", {}, cell("Conduct · ጠባይ", ""), c.terms.map((t) => cell(t.conduct || "")), cell("")),
        h("tr", {}, cell("Days absent · የቀሩባቸው ቀናት", ""), c.terms.map((t) => cell(t.days ? `${t.absent} of ${t.days}` : "")),
          cell(c.terms.some((t) => t.days) ? String(c.terms.reduce((n, t) => n + t.absent, 0)) : "")))),
    h("section", { class: "rc-remarks" }, h("h2", {}, "Homeroom teacher's remarks · የክፍል ኃላፊ አስተያየት"),
      terms.map((t, i) => h("p", {}, h("strong", {}, `${t.name}: `), c.terms[i].remark || h("span", { class: "rc-line" })))),
    h("p", { class: "rc-decision" }, "Decision · ውሳኔ:  ☐ Promoted to grade ______ · ወደ ______ ክፍል ተዛውሯል   ☐ Not promoted · አልተዛወረም"),
    h("div", { class: "cert-signs rc-signs" },
      h("div", {}, h("i"), "Homeroom teacher · የክፍል ኃላፊ"),
      h("div", {}, h("i"), "Director · ርዕሰ መምህር"),
      h("div", {}, h("i"), "Parent or guardian · ወላጅ/አሳዳጊ")))));
  printPages(pages);
}
