// Streaks and badges per class, and printable certificates (A4 landscape, English and Amharic).

import { api, session } from "../api.js";
import { busy, empty, field, h, pageHead, select, toast } from "../ui.js";
import { classTabs, myClasses, pickClass, printPages } from "./shared.js";

const DAY = 86400 * 1000;

/** What a badge is for, in both languages (certificates carry both). */
export function badgeText(b) {
  const unit = b.unit ? `Unit ${b.unit.number}: ${b.unit.title}` : "";
  const unitAm = b.unit ? `ምዕራፍ ${b.unit.number}፦ ${b.unit.title}` : "";
  return {
    master: { en: `Mastered ${unit} (80% or more in a quiz)`, am: `${unitAm} — በፈተና የ80% እና ከዚያ በላይ ውጤት`, short: `Master · ${b.unit?.title}` },
    reader: { en: `Read every lesson of ${unit}`, am: `${unitAm} — ሁሉንም ትምህርቶች ማንበብ`, short: `Read all · ${b.unit?.title}` },
    solver: { en: `${b.count} textbook exercises answered right`, am: `${b.count} የመማሪያ መጽሐፍ መልመጃዎችን በትክክል መመለስ`, short: `${b.count} exercises right` },
  }[b.kind];
}

export function weekDots(recent) {
  const label = { done: "practised", missed: "not enough practice", closed: "school closed" };
  return h("span", { class: "week-dots", "aria-label": `Last ${recent.length} weeks` },
    recent.map((s, i) => h("i", { class: s, title: `${i === recent.length - 1 ? "This week" : `${recent.length - 1 - i} weeks ago`}: ${label[s]}` })));
}

export async function renderAwards(classId) {
  const classes = await myClasses();
  const head = pageHead("Badges & certificates", "Students earn badges for what they do in the app. Print certificates to hand out in class.");
  if (!classes.length) return h("div", {}, head, empty("There are no classes for you yet."));
  const section = pickClass(classes, classId);
  const data = await api(`/school/classes/${section.id}/awards`);
  const weeks = data.streak.weeks;

  const streakCard = h("section", { class: "card streak-card" },
    h("div", { class: "streak-big" }, h("strong", {}, weeks), h("span", {}, weeks === 1 ? "week in a row" : "weeks in a row")),
    h("div", { class: "grow" },
      h("h2", {}, `${data.class.label} practice streak`),
      h("p", { class: "muted" }, "A week counts when the class does at least 5 quizzes, exercises or lessons. Weeks when the whole school is closed do not break it."),
      weekDots(data.streak.recent),
      h("p", { class: "small" }, data.streak.this_week ? "This week already counts." : "This week does not count yet.")));

  if (!data.signed_in) {
    return h("div", {}, head, classTabs(classes, section.id, "awards"), streakCard,
      empty("Badges need a name: they are earned when students sign in with their PIN. Turn on PIN sign-in under School settings."));
  }

  const earned = data.students.flatMap((s) => s.badges.map((b) => ({ student: s, badge: b })));
  const since = select("since", [["7", "Earned in the last 7 days"], ["30", "Earned in the last 30 days"], ["all", "All badges"]], "7");
  const count = h("span", { class: "muted small" });
  const chosen = () => {
    const days = since.value === "all" ? Infinity : Number(since.value);
    return earned.filter(({ badge }) => Date.now() - new Date(badge.earned.gregorian).getTime() <= days * DAY + DAY);
  };
  const recount = () => { count.textContent = `${chosen().length} certificates`; };
  since.addEventListener("change", recount);
  recount();

  const print = h("section", { class: "card" }, h("h2", {}, "Certificates"),
    h("div", { class: "inline-form" }, field("Which badges", since),
      h("button", { class: "btn primary", type: "button", onclick: (e) => busy(e.target, async () => {
        const list = chosen();
        if (!list.length) { toast("No badges in that period", "bad"); return; }
        printCertificates(list, data.class);
      }) }, "Print certificates"), count),
    h("p", { class: "muted small" }, "One certificate per A4 page, landscape, in English and Amharic, with lines for the teacher's and director's signatures."));

  const table = h("section", { class: "card" }, h("h2", {}, "Students"),
    h("table", { class: "table compact" },
      h("thead", {}, h("tr", {}, h("th", {}, "No."), h("th", {}, "Name"), h("th", { class: "num" }, "Weeks in a row"), h("th", {}, "Badges"))),
      h("tbody", {}, data.students.map((s) => h("tr", {},
        h("td", {}, s.roster_no), h("td", {}, s.full_name),
        h("td", { class: "num" }, s.streak.weeks || "–"),
        h("td", {}, s.badges.length
          ? h("div", { class: "badge-list" }, s.badges.map((b) => h("span", { class: `chip badge-chip ${b.kind}`, title: `${badgeText(b).en} · ${b.earned.label_en}` }, `★ ${badgeText(b).short}`)))
          : h("span", { class: "muted" }, "–")))))));

  return h("div", {}, head, classTabs(classes, section.id, "awards"), streakCard, print, table);
}

function printCertificates(list, cls) {
  const school = session.school || {};
  const pages = h("div", { class: "print-pages certificates" }, list.map(({ student, badge }) => {
    const text = badgeText(badge);
    return h("article", { class: "certificate" },
      h("div", { class: "cert-frame" },
        h("p", { class: "cert-school" }, school.name_en || "", school.name_am ? h("span", {}, school.name_am) : null),
        h("div", { class: "cert-star", "aria-hidden": "true" }, "★"),
        h("h1", {}, "Certificate of Achievement", h("span", {}, "የምስክር ወረቀት")),
        h("p", { class: "cert-small" }, "This certificate is presented to · ይህ የምስክር ወረቀት የተሰጠው ለ"),
        h("p", { class: "cert-name" }, student.full_name),
        h("p", { class: "cert-small" }, `${cls.label}`),
        h("p", { class: "cert-for" }, text.en, h("span", {}, text.am)),
        h("p", { class: "cert-small" }, `${badge.earned.label_en} · ${badge.earned.label_am}`),
        h("div", { class: "cert-signs" },
          h("div", {}, h("i"), "Teacher · መምህር"),
          h("div", {}, h("i"), "Director · ርዕሰ መምህር"))));
  }));
  printPages(pages, "landscape");
}
