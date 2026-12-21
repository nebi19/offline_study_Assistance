import { api, can, session } from "../api.js";
import { h, pageHead } from "../ui.js";
import { stat } from "./insights.js";
import { ago, currentYear, myClasses, percent, periodPicker, periodQuery } from "./shared.js";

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
      ["Add teachers and assign their classes", "#/staff", staff.length > 1],
      ["Import each class list", "#/students", classes.length > 0 && classes.every((c) => counts[c.id] > 0)],
    );
  }
  const school_ = can("overview.view") && classes.length ? await schoolPanel(year) : null;
  const todo = steps.some(([, , done]) => !done);
  return h("div", {},
    pageHead(`Welcome, ${session.me.full_name.split(" ")[0]}`,
      year ? `${school?.name_en || ""} · ${year.label}` : "No academic year yet"),
    todo ? h("section", { class: "card" },
      h("h2", {}, "Getting started"),
      h("ol", { class: "checklist" }, steps.map(([label, href, done]) =>
        h("li", { class: done ? "done" : "" }, h("a", { href }, label), done ? h("span", { class: "chip good" }, "Done") : null)))) : null,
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
