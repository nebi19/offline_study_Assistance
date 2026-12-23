// School administration: one page, hash routes, a view module per screen.

import { api, can, hasRole, session, whenSignedOut } from "./api.js";
import { h, mount, toast } from "./ui.js";
import { renderLogin, renderPasswordChange, renderSetup } from "./views/auth.js";
import { renderOverview } from "./views/overview.js";
import { renderSchool } from "./views/school.js";
import { renderYears } from "./views/years.js";
import { renderClasses } from "./views/classes.js";
import { renderStaff } from "./views/staff.js";
import { renderStudents } from "./views/students.js";
import { renderCards } from "./views/cards.js";
import { renderLearning } from "./views/learning.js";
import { renderAnswers } from "./views/answers.js";
import { renderBank } from "./views/bank.js";
import { renderAwards } from "./views/awards.js";
import { renderWorksheets } from "./views/worksheets.js";
import { renderLiveQuiz } from "./views/livequiz.js";
import { renderAudit } from "./views/audit.js";
import { renderInsights, renderLive, renderStudent } from "./views/insights.js";
import { renderMarks } from "./views/marks.js";
import { renderReports } from "./views/reports.js";
import { renderAttendance } from "./views/attendance.js";
import { renderAtRisk } from "./views/atrisk.js";
import { renderTutoring } from "./views/tutoring.js";
import { renderContests } from "./views/contests.js";
import { renderMastery } from "./views/mastery.js";
import { renderReadiness } from "./views/readiness.js";
import { renderCoverage } from "./views/coverage.js";
import { renderQuestions } from "./views/questions.js";
import { renderLeague } from "./views/league.js";
import { renderPacks } from "./views/packs.js";
import { renderGroups } from "./views/groups.js";
import { renderPlans } from "./views/plans.js";
import { renderData, renderSystem } from "./views/system.js";
import { language, setLanguage } from "./i18n.js";
import { crumbs, icon, navGroups } from "./nav.js";

// Menu entries; a staff member sees those their permissions allow.
const ROUTES = [
  { path: "overview", label: "Home", render: renderOverview, show: () => true },
  { path: "learning", label: "Class work", render: renderLearning, show: () => can("units.manage") || can("insights.view") },
  { path: "plans", label: "Lesson plans", render: renderPlans, show: () => can("units.manage") || hasRole("admin", "academic_lead") },
  { path: "insights", label: "Insights", render: renderInsights, show: () => can("insights.view") },
  { path: "mastery", label: "Mastery grid", render: renderMastery, show: () => can("insights.view") },
  { path: "readiness", label: "Exam readiness", render: renderReadiness, show: () => can("insights.view") },
  { path: "awards", label: "Badges & certificates", render: renderAwards, show: () => can("insights.view") },
  { path: "attendance", label: "Attendance", render: renderAttendance, show: () => can("attendance.take") || can("insights.view") },
  { path: "atrisk", label: "Students at risk", render: renderAtRisk, show: () => can("insights.view") || can("overview.view") },
  { path: "marks", label: "Marks", render: renderMarks, show: () => can("marks.enter") || can("marks.lock") },
  { path: "worksheets", label: "Worksheets", render: renderWorksheets, show: () => can("units.manage") },
  { path: "play", label: "Live quiz", render: renderLiveQuiz, show: () => can("units.manage") },
  { path: "contests", label: "Contests", render: renderContests, show: () => can("units.manage") },
  { path: "coverage", label: "Syllabus coverage", render: renderCoverage, show: () => can("units.manage") || can("insights.view") },
  { path: "questions", label: "Student questions", render: renderQuestions, show: () => can("units.manage") },
  { path: "league", label: "Daily problem & league", render: renderLeague, show: () => can("units.manage") || can("insights.view") },
  { path: "packs", label: "Sharing packs", render: renderPacks, show: () => can("units.manage") },
  { path: "tutoring", label: "Tutoring groups", render: renderTutoring, show: () => can("units.manage") && !!session.school?.settings?.tutoring_allowed },
  { path: "bank", label: "Question bank", render: renderBank, show: () => can("units.manage") || can("question_bank.approve") },
  { path: "students", label: "Students", render: renderStudents, show: () => can("students.manage") || can("insights.view") || can("students.print_cards") },
  { path: "classes", label: "Classes & subjects", render: renderClasses, show: () => can("school.manage") },
  { path: "staff", label: "Staff", render: renderStaff, show: () => can("staff.manage") },
  { path: "years", label: "Academic years", render: renderYears, show: () => can("school.manage") },
  { path: "school", label: "School settings", render: renderSchool, show: () => can("school.manage") },
  { path: "system", label: "System", render: renderSystem, show: () => can("system.manage") },
  { path: "data", label: "Exports and data", render: renderData, show: () => can("data.export") },
  { path: "audit", label: "Activity log", render: renderAudit, show: () => can("audit.view") },
];
// Screens opened from another one; "menu" is the entry to highlight.
const HIDDEN_ROUTES = [
  { path: "cards", menu: "students", render: renderCards, show: () => can("students.print_cards") },
  { path: "student", menu: "students", render: renderStudent, show: () => can("insights.view") },
  { path: "answers", menu: "learning", render: renderAnswers, show: () => can("insights.view") },
  { path: "live", menu: "insights", render: renderLive, show: () => can("insights.view") },
  { path: "groups", menu: "mastery", render: renderGroups, show: () => can("insights.view") },
  { path: "reports", menu: "marks", render: renderReports, show: () => can("marks.enter") || can("marks.lock") },
];

const app = document.getElementById("app");
const nav = document.getElementById("nav");
const who = document.getElementById("who");

function route() {
  const [path, ...params] = location.hash.replace(/^#\/?/, "").split("/");
  return { path: path || "overview", params: params.map(decodeURIComponent) };
}

async function start() {
  applyTheme();
  const { configured } = await api("/setup/status");
  if (!configured) return showBare(renderSetup, onSignedIn);
  if (!session.token) return showBare(renderLogin, onSignedIn);
  try {
    session.me = await api("/auth/me");
  } catch {
    return showBare(renderLogin, onSignedIn);
  }
  await onSignedIn();
}

async function onSignedIn() {
  session.me ||= await api("/auth/me");
  if (session.me.must_change_password) return showBare(renderPasswordChange, onSignedIn);
  session.school = await api("/school").catch(() => null);
  document.body.classList.remove("bare");
  renderShell();
  await show();
}

function showBare(render, done) {
  document.body.classList.add("bare");
  nav.replaceChildren();
  who.replaceChildren();
  mount(app, render(done));
}

function renderShell() {
  const name = session.school?.name_en || "School";
  document.getElementById("schoolName").textContent = name;
  document.title = `${name} · Administration`;
  mount(who,
    h("button", { class: "ghost-btn menu-btn", "aria-controls": "nav", "aria-expanded": "false", onclick: (e) => openMenu(!document.body.classList.contains("nav-open"), e.currentTarget) },
      icon("menu"), h("span", {}, "Menu")),
    h("span", { class: "who-name" }, session.me.full_name),
    h("button", { class: "ghost-btn", lang: language() === "am" ? "en" : "am", onclick: () => {
      setLanguage(language() === "am" ? "en" : "am");
      renderShell();
      show();
    } }, language() === "am" ? "English" : "አማርኛ"),
    h("button", { class: "ghost-btn", onclick: signOut }, "Sign out"));
}

function renderNav(current) {
  mount(nav, navGroups(ROUTES.filter((r) => r.show()), current));
}

// On a phone the menu is a panel that slides over the page.
function openMenu(open, button = document.querySelector(".menu-btn")) {
  document.body.classList.toggle("nav-open", open);
  button?.setAttribute("aria-expanded", String(open));
  if (open) nav.querySelector("a.active, a")?.focus();
}
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && document.body.classList.contains("nav-open")) openMenu(false); });
document.addEventListener("click", (e) => {
  if (document.body.classList.contains("nav-open") && !nav.contains(e.target) && !e.target.closest(".menu-btn")) openMenu(false);
});

async function show() {
  if (!session.me) return;
  const { path, params } = route();
  const found = [...ROUTES, ...HIDDEN_ROUTES].find((r) => r.path === path && r.show());
  renderNav(found?.menu || found?.path || "overview");
  openMenu(false);
  const view = found || ROUTES[0];
  const menuRoute = ROUTES.find((r) => r.path === (found?.menu || view.path));
  const box = h("div", { class: "screen" }, h("p", { class: "muted loading" }, "Loading…"));
  mount(app, box);
  try {
    const content = await view.render(...params);
    if (app.contains(box)) mount(box, crumbs(menuRoute, !!found?.menu || params.length > 0), content);
  } catch (err) {
    // Say what happened in plain words and offer a way on, never a dead end.
    mount(box, crumbs(menuRoute, true), h("div", { class: "card problem" },
      h("h2", {}, "This page could not be opened"),
      h("p", { class: "muted" }, err.status >= 500 || !err.status
        ? "Something went wrong on the school computer. Try again; if it keeps happening, tell the person who looks after the system."
        : err.message),
      err.status >= 500 ? h("p", { class: "muted small" }, err.message) : null,
      h("div", { class: "actions start" },
        h("button", { class: "btn primary", onclick: show }, "Try again"),
        h("a", { class: "btn", href: "#/overview" }, "Go to Home"))));
  }
  window.scrollTo(0, 0);
}

async function signOut() {
  await api("/auth/logout", { method: "POST" }).catch(() => {});
  session.token = "";
  session.me = null;
  location.hash = "";
  showBare(renderLogin, onSignedIn);
}

function applyTheme() {
  let theme = "light";
  try { theme = localStorage.getItem("theme") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"); } catch { /* */ }
  document.documentElement.dataset.theme = theme;
}

whenSignedOut(() => {
  toast("Your session ended. Please sign in again.", "bad");
  showBare(renderLogin, onSignedIn);
});
window.addEventListener("hashchange", show);
start().catch((err) => mount(app, h("div", { class: "card" }, h("p", { class: "error" }, err.message))));
