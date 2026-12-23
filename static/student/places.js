// The student's four places (Home, My work, Practice, My progress), the bar that leads to
// them, and the Practice and My progress pages.
// Plain script, loaded before app.js: it uses app.js's helpers (el, fill, t, api, go, state) when called.

// ------------------------------------------------------- one visit to a place
// The pages are redrawn often (every 30 seconds for contests, on a new language or grade), but what a
// card asked the server is kept until the student goes to another page.
let visit = { key: "", view: "", kept: new Map() };

/** What ``make`` returned the first time during this visit. */
function keep(name, make) {
  startVisit();
  if (!visit.kept.has(name)) visit.kept.set(name, make());
  return visit.kept.get(name);
}

/** Forgets the cards of the page before; also when another student, class or language is chosen. */
function startVisit() {
  const key = [state.view, state.studentToken, state.classId, state.lang].join("|");
  if (visit.key === key) return;
  if (visit.view !== state.view) window.scrollTo(0, 0);
  visit = { key, view: state.view, kept: new Map() };
}

/** The page on screen again: other language, reading or game mode, or grade. */
function redrawPlace() {
  renderPlaces();
  ({ home: renderHome, practice: openPractice, progress: openMyProgress, smartreview: openSmartReview })[state.view]?.();
}

// ----------------------------------------------------------------- the bar
const PLACES = [
  { name: "home", label: "placeHome", icon: "home", href: "#", views: ["home"] },
  { name: "work", label: "placeWork", icon: "file", href: "#mywork", views: ["mywork", "review", "contest", "work"], own: true },
  { name: "practice", label: "placePractice", icon: "pencil", href: "#practice", views: ["practice", "unit", "live", "smartreview"] },
  { name: "progress", label: "placeProgress", icon: "chart", href: "#progress", views: ["progress"], own: true },
];
let todo = { token: "", count: null };       // work to do, as last counted by /api/student/my-work

/** The number on "My work". */
function setTodoCount(count) {
  todo = { token: state.studentToken, count };
  renderPlaces();
}

/** The bar of places. Called on every route change and language change. */
function renderPlaces() {
  startVisit();
  const bar = $("#places"), at = location.hash.split("/")[0];
  const signingIn = state.view === "class" && (!state.studentToken || state.mustChange || at === "#signin");
  const playing = state.view === "live" && !!live.token;
  bar.hidden = !!state.exam || signingIn || playing || state.view === "teacher";
  document.body.classList.toggle("has-places", !bar.hidden);
  document.body.classList.toggle("signed-in", !!state.studentToken);
  if (bar.hidden) return;
  bar.setAttribute("aria-label", t("plMenu"));
  const here = at === "#again" ? "practice" : PLACES.find((p) => p.views.includes(state.view))?.name;
  const count = todo.token === state.studentToken && todo.count !== null ? todo.count : state.work.filter((w) => !w.status?.done).length;
  fill(bar, PLACES.filter((p) => !p.own || state.studentToken).map((p) =>
    el("a", { href: p.href, class: p.name === here ? "active" : "", "aria-current": p.name === here ? "page" : null },
      el("span", { class: "places-icon" }, icon(p.icon), p.name === "work" && count ? el("b", {}, count > 99 ? "99+" : count) : null),
      el("span", {}, t(p.label)))));
}

// -------------------------------------------------------------------- home
const SOON = 2 * 86400;            // contests this close are "happening now"; later ones are in My work
const TODO_SHOWN = 5;

/** Home for a signed-in student: what matters today, and the way to everything else. */
function studentHome() {
  const { news, line } = keep("welcome", welcome);
  return [
    renderLiveEntry(false),
    renderContestsCard(contestsNow()),
    renderContinue() || startHere(),
    el("a", { class: "row-link card", href: "#practice" }, icon("book"), el("strong", { class: "grow" }, t("plLessons")), icon("right")),
    keep("todo", todoCard),
    news,
    keep("smart", () => smartReviewCard()),
    keep("daily", renderDailyCard),
    line,
  ];
}

const contestsNow = () => state.contests.filter((c) => c.phase === "running" || (c.phase === "upcoming" && c.starts_at - serverNow() < SOON));

/** For a student who has not read anything yet: the first lesson. */
function startHere() {
  const grade = state.library.find((g) => g.grade === state.grade) || state.library[0];
  const unit = grade?.units.find((u) => readCount(u) < u.sections.length);
  const section = unit?.sections.find((s) => !progress.read[s.id]);
  return section ? continueCard(t("startHere"), { ...unit, grade: grade.grade }, section) : null;
}

/** The first pieces of work to do, those past their date first. */
function todoCard() {
  const box = el("div", {}, renderWork());
  api("/api/student/my-work").then((r) => r.json()).then(({ overdue, todo: open }) => {
    setTodoCount(overdue.length + open.length);
    const above = new Set(contestsNow().map((c) => c.id));
    const items = [...overdue, ...open].filter((w) => !above.has(w.id));
    fill(box, el("section", { class: "work card" },
      el("div", { class: "card-head" }, el("h2", {}, t("plTodo")), el("a", { href: "#mywork" }, t("plSeeAll"))),
      items.length ? el("ul", {}, items.slice(0, TODO_SHOWN).map(todoRow)) : el("p", { class: "muted" }, t("plNothing"))));
  }).catch(() => { /* the list of the teacher's work stays */ });
  return box;
}

function todoRow(item) {
  const row = workRow(item);
  return row.tagName === "LI" ? row : el("li", {}, row);
}

/** Tells the server that Home was opened; draws what is new since the last visit and the line about progress. */
function welcome() {
  const news = el("div", {}), line = el("div", {});
  api("/api/student/my-progress/visit", { method: "POST" }).then((r) => r.json()).then((w) => {
    fill(news, w.news.length ? el("section", { class: "work card news" }, el("h2", {}, t("plNew")), el("ul", {}, w.news.map(newsRow))) : null);
    fill(line, el("a", { class: "row-link card", href: "#progress" }, icon("chart"),
      el("span", { class: "grow" },
        el("strong", {}, w.strong ? t("plStrongIn")(w.strong, w.units) : t("placeProgress")),
        el("small", { class: "muted" }, w.exam ? examText(w.exam.days_left) : t("plSee"))),
      icon("right")));
  }).catch(() => {});
  return { news, line };
}

const examText = (days) => (days === 0 ? t("rdToday") : days === 1 ? t("rdTomorrow") : t("rdDays")(days));

const NEWS = {
  marks: ["chart", "plMarks"], answer: ["chat", "plAnswer"], results: ["star", "plResults"],
  work: ["file", "plWork"], contest: ["clock", "plContest"], badge: ["star", "plBadge"], note: ["chat", "plNote"],
};
const NEWS_LIST = { work: "#mywork", contest: "#mywork", results: "#mywork/done", note: "#mywork" };   // where several are listed

function newsRow(n) {
  const [sign, text] = NEWS[n.kind];
  const link = (n.count > 1 && NEWS_LIST[n.kind]) || n.link;
  const open = async () => {
    if (n.kind === "work") await loadLibrary().catch(() => {});      // set, or its unit opened, after this page was loaded
    go(link);
  };
  return el("li", {}, el("button", { class: "work-item", type: "button", onclick: open }, icon(sign),
    el("strong", { class: "grow" }, n.count > 1 ? t(`${text}N`)(n.count) : t(text)(state.lang === "am" ? n.title_am : n.title)),
    icon("right")));
}

// ---------------------------------------------------------------- practice
/** #practice; #practice/questions puts the answers of the teacher first. */
function openPractice() {
  showView("practice");
  const questions = keep("questions", renderQuestionsCard);
  const askedFor = location.hash === "#practice/questions";
  fill($("#practice"),
    el("div", { class: "page-head" }, el("h1", {}, t("placePractice"))),
    askedFor ? questions : null,
    renderLiveEntry(),
    keep("smart", () => smartReviewCard(true)),
    keep("again", renderAgainCard),
    renderUnits(),
    el("div", { class: "practice-more" },
      askedFor ? null : questions,
      keep("league", leagueCard),
      keep("group", renderPeerGroup)));
}

/** The league of the student's grade, from the same answer as the problem of the day. */
function leagueCard() {
  if (!state.studentToken) return null;
  const box = el("div", {});
  api("/api/student/league").then((r) => r.json()).then(({ problem }) => {
    const league = problem && dailyLeague(problem);
    if (league) fill(box, el("section", { class: "work card league-card" }, league));
  }).catch(() => {});
  return box;
}

// ------------------------------------------------------------- my progress
/** #progress */
function openMyProgress() {
  showView("progress");
  const head = el("div", { class: "page-head" }, el("h1", {}, t("placeProgress")));
  if (!state.studentToken) {
    fill($("#myProgress"), head, el("div", { class: "card intro" }, el("p", {}, t("plSignIn")),
      el("a", { class: "btn primary", href: "#signin" }, t("signIn"))));
    return;
  }
  fill($("#myProgress"), head, keep("mine", progressCards), keep("readiness", renderReadinessCard), keep("awards", renderAwards));
}

function progressCards() {
  const box = el("div", {}, el("div", { class: "loader" }, el("i"), el("i"), el("i")));
  api("/api/student/my-progress").then((r) => r.json())
    .then((p) => fill(box, marksCard(p.marks), attendanceCard(p.attendance), topicsCard(p.topics)))
    .catch((err) => fill(box, el("p", { class: "error" }, errorText(err))));
  return box;
}

/** The school's own name for a term, or "Semester 1" in the student's language. */
const termName = (name) => { const n = /^Semester (\d)$/.exec(name); return n ? t("plTerm")(n[1]) : name; };
const markText = (n) => String(Math.round(n * 100) / 100);

function marksCard(terms) {
  return el("section", { class: "work card my-marks" }, el("h2", {}, t("plMyMarks")),
    terms.length ? terms.map((term) => [el("h3", {}, termName(term.term)), term.subjects.map((s) => subjectMarks(s, term.subjects.length < 3))])
      : el("p", { class: "muted" }, t("plNoMarks")));
}

function subjectMarks(s, open) {
  const name = el("strong", { class: "grow" }, (state.lang === "am" && s.name_am) || s.name_en);
  if (!s.finished) return el("div", { class: "subject-marks waiting" }, name, el("small", { class: "muted" }, t("plWaiting")));
  return el("details", { class: "subject-marks", open },
    el("summary", {}, name, s.total === null ? null
      : el("span", { class: "mark-total" }, el("strong", {}, markText(s.total)), el("small", { class: "muted" }, t("plOutOf")))),
    el("ul", {}, s.tests.map((x) => el("li", {}, el("span", { class: "grow" }, x.name),
      x.score === null ? el("small", { class: "muted" }, t("plNoMark")) : el("span", {}, el("strong", {}, markText(x.score)), ` / ${markText(x.max)}`)))));
}

function attendanceCard(a) {
  if (!a) return null;
  const number = (tone, n, label) => el("div", { class: tone }, el("strong", {}, n), el("small", {}, label));
  const missed = a.absent_days.map((d) => el("li", {}, state.lang === "am" ? d.label_am : d.label_en,
    d.excused ? el("small", { class: "muted" }, t("plExcused")) : null));
  return el("section", { class: "work card my-days" }, el("h2", {}, t("plDays")),
    el("p", { class: "muted" }, a.days ? termName(a.term) : t("plNoDays")),
    a.days ? el("div", { class: "day-counts" }, number("good", a.present, t("plPresent")), number("warn", a.late, t("plLate")), number("", a.absent, t("plAbsent"))) : null,
    missed.length ? [el("h3", {}, t("plMissed")), el("ul", {}, missed)] : a.days ? el("p", {}, t("plNeverAbsent")) : null);
}

const STANDINGS = [["strong", "plStrong", "good"], ["growing", "plGrowing", "accented"], ["start", "plStart", ""]];

/** The student's units in three groups; a tap opens the unit. */
function topicsCard(topics) {
  const groups = STANDINGS.map(([standing, word, tone]) => {
    const units = topics.filter((x) => x.standing === standing && unitById(x.id));
    return units.length ? el("div", { class: "topic-group" },
      el("p", {}, el("span", { class: `chip ${tone}` }, t(word)), " ", el("small", { class: "muted" }, t(`${word}Hint`))),
      units.map((u) => el("button", { class: "topic accent", type: "button", style: `--h:${unitHue(unitById(u.id))}`, onclick: () => go(unitHash(u.id)) },
        el("span", { class: "glyph" }, unitGlyph(unitById(u.id))),
        el("span", { class: "grow" }, `${t("unit")} ${u.number}: ${u.title}`), icon("right")))) : null;
  }).filter(Boolean);
  return groups.length ? el("section", { class: "work card my-topics" }, el("h2", {}, t("plTopics")), groups) : null;
}
