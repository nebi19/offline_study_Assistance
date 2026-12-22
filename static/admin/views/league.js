// Daily problem and class league. The app picks one approved question a day for each grade, so a teacher
// has nothing to prepare: this page shows today's problem, how the classes are doing, and the last days.

import { api, can } from "../api.js";
import { busy, confirmDialog, ecLabel, empty, h, mount, pageHead, toast } from "../ui.js";

const LETTERS = "ABCD";

export async function renderLeague() {
  const page = h("div", {});
  const draw = (data) => mount(page, pageHead("Daily problem & league", "One short problem a day for every student, and a friendly table between classes.",
    can("school.manage") && data.on ? switchButton(false, draw) : null), content(data, draw));
  draw(await api("/school/league"));
  return page;
}

function content(data, draw) {
  if (!data.on) {
    return can("school.manage")
      ? empty("The daily problem is switched off for the school. Students do not see it.", switchButton(true, draw))
      : empty("The daily problem is switched off for the school. The administrator can switch it on.");
  }
  if (!data.grades.length) return empty("There are no classes with a maths textbook for you yet.");
  return [
    data.signed_in ? null : h("section", { class: "card notice bad" }, h("p", {},
      "Students take part only when they sign in. The administrator can switch on student sign-in in School settings.")),
    data.grades.map((g) => gradeSection(g, draw)),
    howItWorks(data.points),
  ];
}

const switchButton = (on, draw) => h("button", { class: on ? "btn primary" : "btn", onclick: async (e) => {
  const button = e.currentTarget;
  if (!on && !await confirmDialog("Switch the daily problem off for the whole school? Points are kept.", "Switch off")) return;
  await busy(button, async () => draw(await api("/school/league/switch", { method: "PUT", body: { on } })));
} }, on ? "Switch on" : "Switch off");

// ------------------------------------------------------------------- one grade

function gradeSection(g, draw) {
  return h("section", { class: "league-grade" },
    h("h2", {}, h("span", {}, "Grade"), ` ${g.grade}`),
    h("div", { class: "league-cols" }, todayCard(g, draw), leagueCard(g.league)),
    g.recent.length ? recentCard(g.recent) : null);
}

function todayCard(g, draw) {
  const p = g.today;
  if (!p) {
    return h("section", { class: "card notice bad" }, h("h3", {}, "Today's problem"),
      h("p", {}, "There are no approved questions for this grade yet, so students see no problem."),
      h("p", {}, "Open the question bank and approve some questions. The daily problem then starts by itself."),
      h("a", { class: "btn primary", href: "#/bank" }, "Open the question bank"));
  }
  return h("section", { class: "card" }, h("h3", {}, "Today's problem"),
    p.unit ? h("p", { class: "muted small" }, h("span", {}, "Unit"), ` ${p.unit.number}: ${p.unit.title}`) : null,
    h("p", { class: "league-q" }, p.question),
    h("ol", { class: "league-opts" }, p.options.map((o, i) => h("li", { class: i === p.right ? "right" : "" },
      h("b", {}, LETTERS[i]), h("span", {}, o), i === p.right ? h("span", { class: "chip" }, "Right answer") : null))),
    p.explanation ? h("p", { class: "muted small" }, p.explanation) : null,
    h("p", { class: "league-facts" },
      h("span", {}, h("span", {}, "Answered in my classes"), ": ", h("strong", {}, `${p.answered} / ${g.students}`)),
      h("span", {}, h("span", {}, "Got it right"), ": ", h("strong", {}, String(p.answered_right)))),
    can("units.manage") ? changeButton(g, draw) : null);
}

/** Another problem for today: only while nobody has answered. */
function changeButton(g, draw) {
  if (g.today.replaceable) {
    return h("button", { class: "btn", onclick: (e) => busy(e.currentTarget, async () => {
      draw(await api("/school/league/replace", { method: "POST", body: { problem_id: g.today.id } }));
      toast("Today's problem is changed for the whole grade.");
    }) }, "Choose another problem");
  }
  return h("p", { class: "muted small" }, g.available > 1
    ? "Students have started to answer, so today's problem cannot be changed any more."
    : "To change the problem, first approve more questions in the question bank.");
}

function leagueCard(league) {
  const body = h("div", {});
  const tabs = [["week", "This week"], ["term", "This term"]].filter(([id]) => league[id].length)
    .map(([id, label]) => h("button", { type: "button", onclick: () => show(id) }, label));
  const show = (id) => {
    tabs.forEach((b, i) => b.classList.toggle("active", (i === 0) === (id === "week")));
    mount(body, leagueTable(league[id]));
  };
  if (!league.week.length) mount(body, h("p", { class: "muted" }, "The classes of this grade have no students yet."));
  else show("week");
  return h("section", { class: "card" }, h("h3", {}, "Class league"),
    tabs.length > 1 ? h("div", { class: "pills" }, tabs) : null, body);
}

const leagueTable = (rows) => h("table", { class: "table compact league-table" },
  h("thead", {}, h("tr", {}, h("th", {}, "Place"), h("th", {}, "Class"), h("th", {}, "Points per student"), h("th", {}, "Took part"))),
  h("tbody", {}, rows.map((r) => h("tr", {},
    h("td", {}, r.average ? String(r.rank) : "–"), h("td", {}, h("strong", {}, r.label)),
    h("td", {}, r.average.toFixed(1)), h("td", {}, `${r.took_part} / ${r.students}`)))));

const recentCard = (days) => h("section", { class: "card flush league-recent" }, h("h3", {}, "Last 7 days"),
  h("div", { class: "scroll-x" }, h("table", { class: "table compact" },
    h("thead", {}, h("tr", {}, h("th", {}, "Day"), h("th", {}, "Problem"), h("th", {}, "Right answer"),
      h("th", {}, "Answered in my classes"), h("th", {}, "Got it right"))),
    h("tbody", {}, days.map((d) => h("tr", {}, h("td", { class: "nowrap" }, ecLabel(d.day)), h("td", {}, d.question), h("td", {}, d.answer),
      h("td", {}, String(d.answered)), h("td", {}, String(d.answered_right))))))));

function howItWorks(points) {
  return h("section", { class: "card muted small" }, h("h3", {}, "How it works"),
    h("ul", {},
      h("li", {}, "Every day the app picks one approved question from the question bank for each grade. You do not have to do anything."),
      h("li", {}, "Students who are signed in see it on their page and answer once. They see at once if it was right, with the explanation."),
      h("li", {}, h("span", {}, "Points for a right answer"), `: ${points.right}. `, h("span", {}, "Points for trying"), `: ${points.try}.`),
      h("li", {}, "The league adds up a class's points and divides them by its number of students, so small and large classes compete fairly."),
      h("li", {}, "Saturday and Sunday are optional: students can answer, but missing them does not break their row of days.")));
}
