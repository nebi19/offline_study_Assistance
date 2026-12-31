// Contests and mock exams on the student page: taking one, handing it in, and looking back at it.
// Plain script, loaded before app.js: it uses app.js's helpers (el, fill, t, api, go, state) when called.
//
// Times come with the server's "now": countdowns follow the server's clock, not the device's.
// While it runs, an answer is shown as chosen at once and sent in the background; one that did not
// arrive is kept (also on the device, for a reload) and sent again until the server has it.

const contest = {
  id: "", who: "", data: null, timer: null, askAt: 0, busy: false, notice: "",
  flags: new Set(),        // problems to look at again (kept on this device)
  unsaved: new Map(),      // problem -> { choice, seen: choices the server may have for it }
  saving: false, offline: false,
  dialog: null,            // the open "Finish" summary
  missedOnly: false, trying: new Set(),            // when looking back
};

const contestApi = (rest = "", options = {}) => {
  const stop = new AbortController();              // a dropped Wi-Fi connection can otherwise hang for minutes
  const timer = setTimeout(() => stop.abort(), 8000);
  return api(`/api/student/contests/${encodeURIComponent(contest.id)}${rest}`, { ...options, signal: stop.signal })
    .then((r) => r.json()).finally(() => clearTimeout(timer));
};
/** The server could not be reached or had trouble: worth trying again. */
const notReached = (err) => !err.status || err.status >= 500;
const contestKind = (c) => t(c.kind === "mock" ? "contestMock" : c.exam_mode ? "contestExam" : "contests");
const contestTaking = (d) => d?.phase === "running" && !d.finished;

function openContest(id) {
  document.querySelector(".pdf-overlay .icon-btn")?.click();        // an exam began while the textbook was open
  showView("contest");
  clearInterval(contest.timer);
  if (contest.id !== id || contest.who !== state.studentToken) {    // another contest, or another student on this computer
    contest.dialog?.close();
    Object.assign(contest, { id, who: state.studentToken, data: null, notice: "", offline: false, missedOnly: false });
    contest.flags.clear(); contest.unsaved.clear(); contest.trying.clear();
    $("#contest").replaceChildren();
  }
  if (contest.data) renderContest();                                // the language may have changed since
  loadContest();
  contest.timer = setInterval(() => {
    if (state.view !== "contest") { clearInterval(contest.timer); return; }
    contestTick();
  }, 1000);
}

/** Ask the server how things stand; draw the page again only if something changed. */
async function loadContest() {
  if (contest.busy) return;
  contest.busy = true;
  const { id, who } = contest;
  const current = () => contest.id === id && contest.who === who;
  try {
    const d = await contestApi();
    if (!current()) return;
    const had = contest.data;
    state.clockOffset = d.now - Date.now() / 1000;
    if (had && contestTaking(had) && contestTaking(d)) { Object.assign(had, { ends_at: d.ends_at, now: d.now }); saveAnswers(); }
    else if (!had || had.phase !== d.phase || had.finished !== d.finished) showContest(d);
    contest.askAt = serverNow() + (d.finished ? 10 : 20);
  } catch (err) {
    if (!current()) return;
    contest.askAt = serverNow() + 3;
    if (contest.data && notReached(err)) { contest.offline = true; drawContestBar(); return; }   // keep the page as it is
    contestRefused(err);
  } finally {
    contest.busy = false;
    if (!current()) loadContest();
  }
}

function showContest(d) {
  const before = contest.data;
  contest.data = d;
  contest.offline = false;
  contest.notice = before?.finished && contestTaking(d) ? t("contestContinue") : "";
  if (!before || contestTaking(d)) restoreAnswers(d);
  if (contestTaking(d)) saveAnswers();
  else {
    contest.dialog?.close();
    if (contest.unsaved.size && d.phase === "ended") contest.notice = t("contestLost")([...contest.unsaved.keys()].map((no) => no + 1).join(", "));
    contest.unsaved.clear();
    if (d.phase === "ended") {
      localStorageSet(contestKey(), "");
      contest.trying = new Set(d.me ? [] : d.problem_list.flatMap((p, no) => (p.practice ? [] : [no])));
      if (state.exam === d.id) state.exam = null;
    } else keepOnDevice();
    if (before) loadContests();                    // the home page's list, and perhaps another exam
  }
  renderContest();
}

function contestRefused(err) {
  if (state.exam && state.exam !== contest.id) return;              // api() is already moving to the exam
  if (!notReached(err)) clearInterval(contest.timer);
  const signIn = err.status === 403 && !state.studentToken;
  fill($("#contest"),
    state.exam ? null : el("a", { class: "back-link", href: "#" }, icon("left"), el("span", {}, t("allUnits"))),
    el("div", { class: "card intro" },
      state.exam ? el("p", {}, el("strong", {}, t("contestExamOn"))) : null,
      el("p", {}, signIn ? t("contestSignIn") : notReached(err) ? t("contestNoServer") : errorText(err)),
      signIn ? el("button", { class: "btn primary", onclick: () => go("#signin") }, t("signIn")) : null));
  if (state.exam && !state.studentToken && !notReached(err)) {
    // Not signed in during an exam: wait here until it ends.
    contest.timer = setInterval(async () => {
      if (state.view !== "contest") { clearInterval(contest.timer); return; }
      await loadContests();
      if (!state.exam) { clearInterval(contest.timer); go("#"); }
    }, 15000);
  }
}

/** Once a second: the countdown; now and then, and when it reaches zero, ask the server what changed. */
function contestTick() {
  const d = contest.data;
  if (d?.phase === "ended") return;
  if (d) {
    const left = (d.phase === "upcoming" ? d.starts_at : d.ends_at) - serverNow();
    const clock = $("#contest .contest-clock");
    if (clock) {
      clock.textContent = d.phase === "upcoming" ? t("contestStartsIn")(clockText(left)) : clockText(left);
      clock.classList.toggle("low", d.phase === "running" && left <= 300);
    }
    if (left <= 0) contest.askAt = Math.min(contest.askAt, serverNow() + 2);
  }
  if (serverNow() >= contest.askAt) loadContest();
}

// ----- Saving answers

const contestKey = () => `contest:${contest.id}:${contest.data.student_id}`;

function keepOnDevice() {
  localStorageSet(contestKey(), JSON.stringify({ flags: [...contest.flags], unsaved: [...contest.unsaved] }));
}

/** After a reload: the marks "look again", and answers that had not reached the server yet. */
function restoreAnswers(d) {
  const kept = loadJSON(contestKey(), {});
  const waiting = ([no, u]) => {
    const saved = d.problem_list[no]?.answered;
    return saved !== u.choice && u.seen.includes(saved);            // otherwise: arrived, or answered since on another computer
  };
  contest.flags = new Set(kept.flags || []);
  contest.unsaved = new Map((kept.unsaved || []).filter(waiting));
}

const contestChoice = (no) => contest.unsaved.get(no)?.choice ?? contest.data.problem_list[no].answered;
const contestAnswered = () => contest.data.problem_list.filter((_, no) => contestChoice(no) !== null).length;

function chooseAnswer(no, choice) {
  if (contestChoice(no) === choice) return;
  const seen = contest.unsaved.get(no)?.seen || [contest.data.problem_list[no].answered];
  contest.unsaved.set(no, { choice, seen: [...seen, choice] });
  keepOnDevice();
  drawProblem(no);
  $(`#problem${no} .picked`)?.focus({ preventScroll: true });
  drawContestBar();
  saveAnswers();
}

/** Send what is not saved yet, one after the other, until all of it is. */
async function saveAnswers() {
  if (contest.saving) return;
  contest.saving = true;
  const { id, who } = contest;
  while (contest.unsaved.size && contestTaking(contest.data)) {
    const [no, { choice }] = contest.unsaved.entries().next().value;
    let refused = null;
    try {
      await contestApi("/answers", { method: "POST", body: JSON.stringify({ problem: no, choice }) });
      contest.offline = false;
    } catch (err) { refused = err; }
    if (contest.id !== id || contest.who !== who) break;            // another student meanwhile: this one's answers wait on the device
    if (refused && notReached(refused)) {
      contest.offline = true;
      drawContestBar(); drawProblem(no);
      await new Promise((done) => setTimeout(done, 3000));
      if (contest.id !== id || contest.who !== who) break;
      continue;
    }
    if (refused) {                                                  // signed out, handed in elsewhere, or the time is up
      if (refused.status !== 401) loadContest();
      break;
    }
    contest.data.problem_list[no].answered = choice;
    if (contest.unsaved.get(no)?.choice === choice) contest.unsaved.delete(no);     // not changed again meanwhile
    keepOnDevice();
    drawProblem(no); drawContestBar();
  }
  contest.saving = false;
}

// ----- Handing in

const numberButtons = (numbers, onclick) => el("div", { class: "contest-numbers" },
  numbers.map((no) => el("button", { class: "contest-n", type: "button", onclick: () => onclick(no) }, String(no + 1))));

function jumpTo(no) {
  const card = $(`#problem${no}`);
  card.scrollIntoView({ block: "start" });
  card.focus({ preventScroll: true });
}

function openFinish() {
  if (contest.dialog) return;
  const dialog = el("dialog", { class: "ask-teacher contest-finish" });
  dialog.addEventListener("close", () => { dialog.remove(); contest.dialog = null; });
  contest.dialog = dialog;
  drawFinish();
  document.body.append(dialog);
  dialog.showModal();
}

function drawFinish(error = "") {
  const dialog = contest.dialog, d = contest.data, n = d.problem_list.length, answered = contestAnswered();
  const all = d.problem_list.map((_, no) => no);
  const blank = all.filter((no) => contestChoice(no) === null), flagged = all.filter((no) => contest.flags.has(no));
  const goTo = (no) => { dialog.close(); jumpTo(no); };
  const send = el("button", { class: "btn primary", type: "button", disabled: contest.unsaved.size > 0, onclick: async () => {
    send.disabled = true;
    try {
      showContest(await contestApi("/finish", { method: "POST" }));
      window.scrollTo(0, 0);
    } catch (err) {
      if (!contest.dialog) return;
      if (err.status === 409) { dialog.close(); loadContest(); } else drawFinish(notReached(err) ? t("contestPressAgain") : errorText(err));
    }
  } }, t("contestFinishNow"));
  fill(dialog,
    el("h2", {}, t("contestFinishTitle")),
    el("p", {}, el("strong", {}, answered === n ? t("contestAllAnswered")(n) : t("contestYouAnswered")(answered, n))),
    blank.length ? [el("p", {}, t("contestBlank")), numberButtons(blank, goTo)] : null,
    flagged.length ? [el("p", {}, t("contestFlagged")), numberButtons(flagged, goTo)] : null,
    el("p", { class: "muted" }, t("contestNoUndo")),
    contest.unsaved.size ? el("p", { class: "contest-trouble", role: "status" }, t("contestWaitSaving")) : null,
    error ? el("p", { class: "error", role: "alert" }, error) : null,
    el("div", { class: "actions" },
      el("button", { class: "btn", type: "button", onclick: () => dialog.close() }, t("contestGoBack")), send));
}

// ----- The page

function renderContest() {
  const d = contest.data;
  if (typeof renderPlaces === "function") renderPlaces();           // the bar of places comes back when an exam ends
  if (d.phase === "ended") contest.missedOnly = contest.missedOnly && !!d.me && d.me.solved < d.problem_list.length;
  const locked = state.exam === d.id;
  fill($("#contest"),
    locked && !d.finished ? el("p", { class: "contest-lock" }, icon("check"), t("contestExamOn"))
      : locked ? null : el("a", { class: "back-link", href: "#" }, icon("left"), el("span", {}, t("allUnits"))),
    el("div", { class: "page-head contest-head" },
      el("div", {},
        el("h1", {}, d.title),
        el("p", { class: "muted" }, t("contestProblems")(d.problems, d.duration_minutes),
          d.exam_mode || d.kind === "mock" ? el("span", { class: "chip star" }, contestKind(d)) : null)),
      d.phase === "upcoming" ? el("div", { class: "contest-clock", role: "timer" }) : null),
    contest.notice ? el("p", { class: "contest-trouble", role: "status" }, contest.notice) : null,
    d.phase === "upcoming" ? contestWaiting(d) : d.phase === "ended" ? contestResult(d) : d.finished ? contestHandedIn(d) : contestPaper(d));
  if (contestTaking(d)) drawContestBar();
  contestTick();
}

const contestWaiting = (d) => el("div", { class: "card intro" }, el("p", {}, t("contestWait")),
  d.exam_mode ? el("p", { class: "muted" }, t("contestExamNote")) : null);

const contestPaper = (d) => [
  el("div", { class: "contest-bar" },
    el("div", { class: "contest-clock", role: "timer", title: t("contestTimeLeft") }),
    el("button", { class: "btn contest-count", type: "button", title: t("contestToNumbers"),
      onclick: () => $("#contestNumbers").scrollIntoView({ block: "start" }) }),
    el("button", { class: "btn primary", type: "button", onclick: openFinish }, t("contestFinish")),
    el("p", { class: "contest-trouble", role: "status", hidden: true }, t("contestNotSaved"))),
  el("section", { class: "card contest-map", id: "contestNumbers" },
    el("p", { class: "muted small" }, t("contestChange")),
    el("div", { class: "contest-numbers" }, d.problem_list.map((_, no) => contestNumber(no))),
    el("p", { class: "contest-legend muted small" },
      el("span", {}, el("i", { class: "contest-n done" }), t("contestLegendDone")),
      el("span", {}, el("i", { class: "contest-n" }), t("contestNoAns")),
      el("span", {}, el("i", { class: "contest-n flag" }), t("contestFlag")))),
  d.problem_list.map((p, no) => contestProblem(p, no)),
  el("div", { class: "card contest-end" }, el("p", {}, t("contestEndNote")),
    el("button", { class: "btn primary big", type: "button", onclick: openFinish }, t("contestFinish"))),
];

function contestNumber(no) {
  const done = contestChoice(no) !== null, flag = contest.flags.has(no);
  const label = [no + 1, t(done ? "contestLegendDone" : "contestNoAns"), flag ? t("contestFlag") : ""].filter(Boolean).join(", ");
  return el("button", { class: `contest-n${done ? " done" : ""}${flag ? " flag" : ""}`, id: `number${no}`, type: "button",
    "aria-label": label, onclick: () => jumpTo(no) }, String(no + 1));
}

/** The count, whether everything is saved, and the open "Finish" summary. */
function drawContestBar() {
  const bar = $("#contest .contest-bar");
  if (!bar) return;
  bar.querySelector(".contest-count").textContent = t("contestAnswered")(contestAnswered(), contest.data.problem_list.length);
  bar.querySelector(".contest-trouble").hidden = !contest.offline;
  if (contest.dialog) drawFinish();
}

function drawProblem(no) {
  const card = $(`#problem${no}`);
  if (!card) return;
  const focused = card.contains(document.activeElement) ? [...card.querySelectorAll("button")].indexOf(document.activeElement) : -1;
  card.replaceWith(contestProblem(contest.data.problem_list[no], no));
  $(`#number${no}`).replaceWith(contestNumber(no));
  if (focused >= 0) $(`#problem${no}`).querySelectorAll("button")[focused]?.focus({ preventScroll: true });
}

const contestQuestion = (p) => el("div", { class: "contest-q" },
  el("span", { class: "contest-no" }, String(p.number)), el("div", {}, inline(p.question)));
const contestOption = (text, i, tag, attrs, note) => el(tag, attrs,
  el("span", { class: "contest-letter" }, LETTERS[i]), el("span", { class: "contest-text" }, inline(text), note ? el("small", {}, note) : null));

function contestProblem(p, no) {
  const choice = contestChoice(no), unsaved = contest.unsaved.has(no), flag = contest.flags.has(no);
  return el("article", { class: `card contest-problem${flag ? " flag" : ""}`, id: `problem${no}`, tabindex: "-1" },
    contestQuestion(p),
    el("div", { class: "contest-opts" }, p.options.map((text, i) => contestOption(text, i, "button",
      { class: `contest-opt${i === choice ? " picked" : ""}`, type: "button", "aria-pressed": String(i === choice), onclick: () => chooseAnswer(no, i) }))),
    el("div", { class: "contest-foot" },
      el("button", { class: "btn contest-flag", type: "button", "aria-pressed": String(flag), onclick: () => {
        if (!contest.flags.delete(no)) contest.flags.add(no);
        keepOnDevice(); drawProblem(no); drawContestBar();
      } }, icon("flag"), t("contestFlag")),
      choice === null ? null
        : unsaved ? el("span", { class: contest.offline ? "contest-unsaved" : "muted small" }, t(contest.offline ? "contestNotSaved" : "contestSaving"))
          : el("span", { class: "contest-ok" }, icon("check"), t("contestSaved"))));
}

const contestHandedIn = (d) => el("div", { class: "card contest-result", role: "status" },
  el("h2", {}, t("contestHandedIn")),
  el("p", {}, t("contestYouAnswered")(d.answered, d.problems)),
  el("p", {}, t("contestResultsAt")(d.ends_clock)),
  el("div", { class: "contest-clock", role: "timer", title: t("contestTimeLeft") }),
  state.exam === d.id
    ? [el("p", { class: "muted" }, t("contestOthersWork")),
       el("button", { class: "btn primary big", type: "button", onclick: async () => { await signOutStudent(); go("#signin"); } }, t("signOut")),
       el("p", { class: "muted small" }, t("contestSignOutNote"))]
    : el("a", { class: "btn primary big", href: "#" }, t("contestHome")));

// ----- Looking back

function contestResult(d) {
  const me = d.me, n = d.problem_list.length, missed = me ? n - me.solved : 0;
  const filter = (label, value) => el("button", { type: "button", class: contest.missedOnly === value ? "active" : "",
    "aria-pressed": String(contest.missedOnly === value), onclick: () => { contest.missedOnly = value; renderContest(); } }, label);
  return [
    el("div", { class: "card contest-result", role: "status" },
      me ? [el("p", { class: "contest-big" }, t("contestRightOf")(me.solved, n)), el("p", {}, t("contestYourPlace")(me.rank, d.standings.length))]
        : [el("h2", {}, t("contestNotTaken")), el("p", { class: "muted" }, t("contestNotTakenNote"))]),
    d.standings.length ? el("details", { class: "card contest-standings", open: !!me }, el("summary", {}, t("contestBoard")),
      el("ol", {}, d.standings.slice(0, 10).concat(me && me.rank > 10 ? [me] : []).map((s) =>
        el("li", { class: me && s.student_id === me.student_id ? "me" : "" },
          el("span", { class: "rank" }, String(s.rank)), el("span", { class: "grow" }, s.name, el("small", { class: "muted" }, ` ${s.class}`)),
          el("strong", {}, `${s.solved}/${n}`), el("small", { class: "muted" }, t("contestMinutes")(s.penalty_minutes)))))) : null,
    me && missed ? el("div", { class: "pills contest-filter", role: "group" },
      filter(t("contestAllProblems"), false), filter(t("contestMissed")(missed), true)) : null,
    me && !missed ? el("p", { class: "q-feedback ok" }, t("contestAllRight")) : null,
    d.problem_list.map((p, no) => (contest.missedOnly && p.correct ? null : contest.trying.has(no) ? contestTry(p, no) : contestReview(p, no, d))),
  ];
}

/** One problem afterwards: the student's answer beside the right one. */
function contestReview(p, no, d) {
  const option = (text, i) => contestOption(text, i, "div",
    { class: `contest-opt${i === p.right ? " right" : i === p.answered ? " wrong" : ""}` },
    [i === p.answered ? t("contestYourAns") : "", i === p.right ? t("contestRightAns") : ""].filter(Boolean).join(" · "));
  return el("article", { class: "card contest-problem", id: `problem${no}` },
    contestQuestion(p),
    d.me ? el("p", { class: `contest-verdict ${p.correct ? "ok" : "no"}` }, icon(p.correct ? "check" : "x"),
      t(p.answered === null ? "contestNoAns" : p.correct ? "contestRight" : "contestWrong")) : null,
    el("div", { class: "contest-opts" }, p.options.map(option)),
    p.explanation ? el("p", { class: "contest-explain" }, inline(p.explanation)) : null,
    p.practice ? el("p", { class: `contest-verdict ${p.practice.correct ? "ok" : "no"}`, role: "status" }, icon(p.practice.correct ? "check" : "x"),
      `${t("contestPractice")}: ${LETTERS[p.practice.choice]} · ${t(p.practice.correct ? "contestRight" : "contestWrong")}`) : null,
    p.correct ? null : el("div", {}, el("button", { class: "btn", type: "button",
      onclick: () => { contest.trying.add(no); drawPractice(no); } }, icon("refresh"), t("contestTryAgain"))));
}

/** The same problem without its answer, to try again. Nothing here changes the result. */
function contestTry(p, no) {
  const error = el("p", { class: "error", role: "alert" });
  const send = async (choice) => {
    error.textContent = "";
    try {
      const r = await contestApi("/answers", { method: "POST", body: JSON.stringify({ problem: no, choice, practice: true }) });
      p.practice = { choice, correct: r.correct };
      contest.trying.delete(no);
      drawPractice(no);
    } catch (err) { error.textContent = notReached(err) ? t("contestPressAgain") : errorText(err); }
  };
  return el("article", { class: "card contest-problem", id: `problem${no}` },
    contestQuestion(p),
    el("p", { class: "muted small" }, t("contestPracticeNote")),
    el("div", { class: "contest-opts" }, p.options.map((text, i) =>
      contestOption(text, i, "button", { class: "contest-opt", type: "button", onclick: () => send(i) }))),
    error);
}

function drawPractice(no) {
  const d = contest.data, p = d.problem_list[no];
  $(`#problem${no}`).replaceWith(contest.trying.has(no) ? contestTry(p, no) : contestReview(p, no, d));
  $(`#problem${no} button`)?.focus({ preventScroll: true });
}
