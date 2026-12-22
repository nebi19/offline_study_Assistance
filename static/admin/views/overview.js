import { api, can, session } from "../api.js";
import { language } from "../i18n.js";
import { h, pageHead } from "../ui.js";
import { stat } from "./insights.js";
import { ago, currentYear, myClasses, percent, periodPicker, periodQuery, printPages } from "./shared.js";

export async function renderOverview() {
  const [year, classes] = await Promise.all([currentYear(), myClasses()]);
  const school = session.school;
  const steps = [];
  if (can("school.manage")) {
    const subjects = (await api("/school/subjects")).subjects;
    const staff = can("staff.manage") ? (await api("/school/staff")).staff : [];
    const { by_class: counts } = await api("/school/students/counts");
    steps.push(
      ["Create the academic year", "#/years", !!year],
      ["Add subjects (e.g. Mathematics)", "#/classes", subjects.length > 0],
      ["Create classes (e.g. 7A, 8B)", "#/classes", classes.length > 0],
      school?.school_type === "tutor"
        ? ["Give yourself your classes and subjects (Staff → your name)", "#/staff", (await api("/school/teaching")).assignments.length > 0]
        : ["Add teachers and assign their classes", "#/staff", staff.length > 1],
      ["Import each class list", "#/students", classes.length > 0 && classes.every((c) => counts[c.id] > 0)],
    );
  }
  const [week, school_] = can("overview.view") && classes.length
    ? await Promise.all([weekCard(), schoolPanel(year)]) : [null, null];
  const todo = steps.some(([, , done]) => !done);
  return h("div", {},
    pageHead(`Welcome, ${session.me.full_name.split(" ")[0]}`,
      year ? `${school?.name_en || ""} · ${year.label}` : "No academic year yet"),
    todo ? h("section", { class: "card" },
      h("h2", {}, "Getting started"),
      h("ol", { class: "checklist" }, steps.map(([label, href, done]) =>
        h("li", { class: done ? "done" : "" }, h("a", { href }, label), done ? h("span", { class: "chip good" }, "Done") : null)))) : null,
    week,
    school_,
    h("section", {},
      h("h2", { class: "spaced" }, can("school.manage") ? "Classes this year" : "Your classes"),
      classes.length
        ? h("div", { class: "tiles" }, classes.map((c) => h("article", { class: "tile card" },
            h("strong", { class: "big-label" }, c.label),
            h("div", { class: "tile-links" },
              (can("units.manage") || can("insights.view")) ? h("a", { class: "link", href: `#/learning/${c.id}` }, "Class work") : null,
              (can("students.manage") || can("insights.view")) ? h("a", { class: "link", href: `#/students/${c.id}` }, "Students") : null))))
        : h("p", { class: "muted" }, can("school.manage")
            ? "Create the academic year and its classes to begin."
            : "You have no classes yet. Ask the administrator to assign your classes.")),
    h("p", { class: "muted small foot" }, "Students use the study app at ", h("a", { class: "link", href: "/" }, location.host + "/"), "."));
}

// ------------------------------------------- this week, against last week

const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;

function change(now, before, unit = "") {
  if (now === null || before === null || now === before) return h("span", { class: "delta same" }, "same as last week");
  const up = now > before;
  return h("span", { class: `delta ${up ? "up" : "down"}` }, `${up ? "▲" : "▼"} ${Math.abs(Math.round((now - before) * 10) / 10)}${unit} on last week`);
}

// What went well and what needs a look, in plain sentences (for the screen and the printed page).
function weekNews(d) {
  const wins = [], watch = [];
  const kept = d.classes.filter((c) => c.streak.this_week);
  for (const c of kept) wins.push(`${c.class.label} met its practice goal${c.streak.weeks > 1 ? ` (${c.streak.weeks} weeks in a row)` : ""}`);
  const badged = d.classes.filter((c) => c.badges);
  if (badged.length) wins.push(`${plural(badged.reduce((n, c) => n + c.badges, 0), "badge", "badges")} earned (${badged.map((c) => `${c.class.label}: ${c.badges}`).join(", ")})`);
  if (d.live_quizzes) wins.push(`${plural(d.live_quizzes, "live class quiz", "live class quizzes")} with ${plural(d.live_players, "player", "players")}`);
  const [busiest, next] = [...d.classes].sort((a, b) => b.active_students - a.active_students);
  if (busiest?.active_students && busiest.active_students > (next?.active_students ?? 0)) wins.push(`Most active class: ${busiest.class.label} (${plural(busiest.active_students, "student", "students")})`);
  const quiet = d.classes.filter((c) => !c.active_students && !c.streak.this_week).map((c) => c.class.label);
  if (quiet.length) watch.push(`No practice yet this week: ${quiet.join(", ")}`);
  if (d.at_risk) watch.push(`${plural(d.at_risk, "student", "students")} at risk (missing school or failing): see Students at risk`);
  if (d.hardest) watch.push(`Hardest unit: Grade ${d.hardest.grade}, ${d.hardest.label} (${percent(d.hardest.score)} of ${d.hardest.answers} answers right)`);
  return { wins, watch };
}

async function weekCard() {
  const [d, risk] = await Promise.all([api("/school/highlights"), api("/school/at-risk").catch(() => null)]);
  d.at_risk = risk ? risk.at_risk.length : 0;
  const t = d.this_week, l = d.last_week;
  const since = language() === "am" ? d.starts.label_am : d.starts.label_en;
  const { wins, watch } = weekNews(d);
  const tile = (label, now, before, show = (x) => x, unit = "") =>
    h("div", { class: "card stat" }, h("strong", {}, show(now)), h("span", { class: "muted small" }, label), change(now, before, unit));
  return h("section", { class: "card week-card" },
    h("div", { class: "row wrap" }, h("h2", {}, "This week"), h("span", { class: "muted small" }, `Since Monday, ${since}`),
      h("button", { class: "btn no-print push", onclick: () => printWeek(d) }, "Print weekly highlights")),
    h("div", { class: "stats" },
      tile("Active students", t.active_students, l.active_students),
      tile("Quizzes", t.quizzes, l.quizzes),
      tile("Quiz average", t.quiz_average, l.quiz_average, percent, " points"),
      tile("Exercises checked", t.exercises, l.exercises),
      tile("Questions asked", t.questions, l.questions)),
    h("div", { class: "week-news" },
      h("div", {}, h("h3", {}, "Going well"), wins.length ? h("ul", {}, wins.map((w) => h("li", {}, w))) : h("p", { class: "muted" }, "Nothing yet this week.")),
      watch.length ? h("div", {}, h("h3", {}, "Worth a look"), h("ul", {}, watch.map((w) => h("li", {}, w)))) : null));
}

function printWeek(d) {
  const school = session.school || {};
  const t = d.this_week, l = d.last_week;
  const { wins, watch } = weekNews(d);
  const row = (label, now, before, show = (x) => x) => h("tr", {}, h("td", {}, label), h("td", { class: "num" }, show(now)), h("td", { class: "num" }, show(before)));
  const page = h("div", { class: "print-pages week-print" }, h("article", {},
    h("p", { class: "ws-school" }, [school.name_en, school.name_am].filter(Boolean).join(" · ")),
    h("h1", {}, "Weekly highlights"),
    h("p", { class: "ws-sub" }, `Week from Monday ${d.starts.label_en} · ${d.starts.label_am}`),
    h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, ""), h("th", { class: "num" }, "This week"), h("th", { class: "num" }, "Last week"))),
      h("tbody", {}, row("Active students", t.active_students, l.active_students), row("Quizzes", t.quizzes, l.quizzes),
        row("Quiz average", t.quiz_average, l.quiz_average, percent), row("Exercises checked", t.exercises, l.exercises),
        row("Questions asked", t.questions, l.questions))),
    h("h2", {}, "Going well"), wins.length ? h("ul", {}, wins.map((w) => h("li", {}, w))) : h("p", {}, "Nothing yet this week."),
    watch.length ? [h("h2", {}, "Worth a look"), h("ul", {}, watch.map((w) => h("li", {}, w)))] : null,
    h("h2", {}, "By class"),
    h("table", {}, h("thead", {}, h("tr", {}, ["Class", "Active students", "Quizzes", "Quiz average", "Exercises", "Streak (weeks)", "Badges"].map((x, i) => h("th", { class: i ? "num" : "" }, x)))),
      h("tbody", {}, d.classes.map((c) => h("tr", {}, [c.class.label, c.active_students, c.quizzes, percent(c.quiz_average), c.exercises, c.streak.weeks, c.badges]
        .map((x, i) => h("td", { class: i ? "num" : "" }, x)))))),
    h("div", { class: "cert-signs week-signs" }, h("div", {}, h("i"), "Director · ርዕሰ መምህር"))));
  printPages(page);
}

// ------------------------------------------- the whole school, for its leadership

async function schoolPanel(year) {
  const d = await api(`/school/overview?${periodQuery()}`);
  const box = h("section", {});
  const refresh = async () => box.replaceWith(await schoolPanel(year));
  const sum = (key) => d.classes.reduce((n, c) => n + c[key], 0);
  const taken = d.classes.filter((c) => c.quiz_average !== null);
  const average = taken.length ? taken.reduce((n, c) => n + c.quiz_average * c.quizzes, 0) / sum("quizzes") : null;
  const quiet = d.classes.filter((c) => c.students && !c.last_activity).map((c) => c.label);
  const low = d.units.filter((u) => u.quiz_answers + u.exercises >= 5 && u.score < 60);
  const table = (title, heads, rows) => h("section", { class: "card flush" }, h("h2", { class: "pad" }, title), h("div", { class: "scroll" }, h("table", { class: "table compact" },
    h("thead", {}, h("tr", {}, heads.map((x, i) => h("th", { class: i ? "num" : "" }, x)))),
    h("tbody", {}, rows.map((r) => h("tr", {}, r.map((x, i) => h("td", { class: i ? "num" : "" }, x))))))));
  box.append(...[
    h("div", { class: "row wrap" }, periodPicker(year, refresh), h("button", { class: "btn no-print", onclick: () => window.print() }, "Print")),
    h("div", { class: "stats" }, stat("Students", sum("students")), stat("Questions", sum("questions")), stat("Quizzes", sum("quizzes")), stat("Quiz average", percent(average)), stat("Work set", sum("assignments"))),
    quiet.length || low.length ? h("section", { class: "card notice bad" }, h("h2", {}, "Needs attention"), h("ul", {},
      quiet.length ? h("li", {}, `No activity in this period: ${quiet.join(", ")}`) : null,
      low.map((u) => h("li", {}, `Grade ${u.grade}, ${u.label}: ${percent(u.score)} of answers right`)))) : null,
    table("By class", ["Class", "Students", "Active students", "Questions", "Quizzes", "Quiz average", "Work set", "Last used"], d.classes.map((c) => [
      h("a", { class: "link", href: `#/insights/${c.id}` }, c.label), c.students, c.active_students, c.questions, c.quizzes, percent(c.quiz_average), c.assignments, ago(c.last_activity)])),
    d.units.length ? table("By unit", ["Unit", "Questions", "Not in the book", "Answers", "Right answers"], d.units.map((u) => [
      `Grade ${u.grade} · ${u.label}`, u.questions, u.unanswered, u.quiz_answers + u.exercises, percent(u.score)])) : null,
    table("Teachers", ["Teacher", "Work set", "Marks entered", "Bank questions", "Last sign-in"], d.staff.map((s) => [
      s.full_name, s.assignments, s.marks_entered, s.questions_written, ago(s.last_login)])),
  ].filter(Boolean));
  return box;
}
