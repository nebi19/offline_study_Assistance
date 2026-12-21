import { api, can, session } from "../api.js";
import { h, pageHead } from "../ui.js";
import { currentYear, myClasses } from "./shared.js";

export async function renderOverview() {
  const [year, classes] = await Promise.all([currentYear(), myClasses()]);
  const school = session.school;
  const steps = [];
  if (can("school.manage")) {
    const subjects = (await api("/school/subjects")).subjects;
    const staff = can("staff.manage") ? (await api("/school/staff")).staff : [];
    steps.push(
      ["Create the academic year", "#/years", !!year],
      ["Add subjects (e.g. Mathematics)", "#/classes", subjects.length > 0],
      ["Create classes (e.g. 7A, 8B)", "#/classes", classes.length > 0],
      ["Add teachers and assign their classes", "#/staff", staff.length > 1],
      ["Import each class list", "#/students", false],
    );
  }
  return h("div", {},
    pageHead(`Welcome, ${session.me.full_name.split(" ")[0]}`,
      year ? `${school?.name_en || ""} · ${year.label}` : "No academic year yet"),
    steps.length ? h("section", { class: "card" },
      h("h2", {}, "Getting started"),
      h("ol", { class: "checklist" }, steps.map(([label, href, done]) =>
        h("li", { class: done ? "done" : "" }, h("a", { href }, label), done ? h("span", { class: "chip good" }, "Done") : null)))) : null,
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
