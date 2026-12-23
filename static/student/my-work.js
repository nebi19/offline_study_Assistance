// "My work": everything the teacher set and everything the student did, and looking back at it.
// Plain script, loaded before app.js: it uses app.js's helpers (el, fill, t, api, go, state) when called.

const MW_KINDS = {
  reading: ["book", "mwReading"], quiz: ["quiz", "mwQuiz"], exercises: ["pencil", "mwExercises"], contest: ["star", "mwContest"], live: ["game", "mwLive"],
  mock: ["target", "mwMock"], daily: ["bulb", "mwDaily"], question: ["chat", "mwQuestion"],
};
const MW_FILTERS = { "": "mwAll", quiz: "mwOnlyQuiz", exercises: "mwOnlyExercises", contest: "mwOnlyContest", live: "mwOnlyLive",
  reading: "mwOnlyReading", daily: "mwOnlyDaily", question: "mwOnlyQuestion" };
const MW_TABS = { todo: ["mwTodo", "mwNoTodo"], overdue: ["mwOverdue", "mwNoOverdue"], done: ["mwDone", "mwNoDone"] };

// What is on the page: the lists from the server, the history loaded so far, and the filter.
const mw = { who: "", tab: "todo", data: null, only: "", done: [], total: 0, more: false, error: "" };

const mwLabel = (d) => (state.lang === "am" ? d.label_am : d.label_en);
const mwBusy = () => el("div", { class: "card intro" }, el("div", { class: "loader" }, el("i"), el("i"), el("i")));
const mwGet = async (path) => (await api(`/api/student/my-work${path}`)).json();

// ---------------------------------------------------------------- one row

/** One piece of work, to do or done, as a row that opens it. Also used on the home page. */
function workRow(item) {
  const [ico, kind] = MW_KINDS[item.kind] || MW_KINDS.reading;
  const past = item.at && item.day;                                       // an entry of the history
  const tag = past && item.status !== "not_taken" ? el("span", { class: "muted" }, t(item.from_teacher ? "mwFromTeacher" : "mwOwn")) : null;
  const open = !!item.link;
  return el(open ? "a" : "div", { class: `mw-row ${item.status}${open ? "" : " closed"}`, href: open ? item.link : null },
    el("span", { class: "mw-icon" }, icon(ico)),
    el("span", { class: "mw-body" },
      el("small", { class: "mw-kind" }, t(kind), tag ? [" · ", tag] : null),
      el("strong", {}, workTitle(item)),
      workNote(item).map((line) => el("small", { class: "muted" }, line))),
    el("span", { class: "mw-side" }, workBadge(item), open ? icon("right") : null));
}

function workTitle(item) {
  if (item.kind === "daily") return item.note;
  // The student's own quiz has no name of its own: the unit, in the page's language.
  return item.kind === "quiz" && !item.from_teacher && item.unit ? `${t("unit")} ${item.unit.number}: ${item.unit.title}` : item.title;
}

/** The small lines under the title: the class when there are several, the day, the teacher's note. */
function workNote(item) {
  if (item.day) return [mwLabel(item.day)];
  const cls = (state.myClasses || []).length > 1 ? state.myClasses.find((c) => c.id === item.class_id)?.label : "";
  let when = item.due ? t(item.status === "overdue" ? "mwWasDue" : "due")(mwLabel(item.due)) : "";
  if (item.status === "upcoming" || item.status === "running") {
    const time = new Date((item.at - state.clockOffset) * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    when = item.status === "running" ? "" : t("contestStartsAt")(`${mwLabel(item.due)} · ${time}`);
  }
  return [[cls, when].filter(Boolean).join(" · "), item.link ? item.note : t("mwClosed")].filter(Boolean);
}

function workBadge(item) {
  if (item.score) {
    const { right, total } = item.score;
    if (item.kind === "daily") return el("span", { class: `chip${right ? " good" : ""}` }, t(right ? "correct" : "notQuite"));
    return el("span", { class: `chip${right / total >= 0.5 ? " good" : ""}` }, `${right}/${total}`);
  }
  if (item.status === "not_taken") return el("span", { class: "chip" }, t("mwNotTaken"));
  if (item.status === "running") return el("span", { class: "chip good" }, t("contestRunning"));
  if (item.kind === "contest" || item.kind === "mock") return item.status === "done" ? el("span", { class: "chip" }, t("mwHandedIn")) : null;
  return item.tried && !item.day ? el("span", { class: "chip" }, `${item.tried.right}/${item.tried.total}`) : null;
}

// ---------------------------------------------------------------- the page

/** #mywork, #mywork/overdue, #mywork/done */
async function openMyWork(tab) {
  showView("mywork");
  mw.tab = MW_TABS[tab] ? tab : "todo";
  if (!state.studentToken) { fill($("#myWork"), el("h1", {}, t("placeWork")), mwSignInCard()); return; }
  if (mw.who !== state.studentToken) Object.assign(mw, { who: state.studentToken, data: null, only: "", done: [], total: 0, more: false });
  mw.error = "";
  drawMyWork();                                       // what was here before, while the server answers
  try {
    const data = await mwGet("");
    const same = mw.data && mw.data.total === data.total && mw.done.length;
    mw.data = data;
    if (typeof setTodoCount === "function") setTodoCount(data.counts.todo + data.counts.overdue);      // the number on the bar of places
    if (!mw.only && !same) Object.assign(mw, { done: data.done, total: data.total, more: data.more });
  } catch (err) { mw.error = errorText(err); }
  if (state.view === "mywork") drawMyWork();
}

const mwSignInCard = () => el("div", { class: "card intro" },
  el("div", { class: "art" }, icon("user")), el("h2", {}, t("mwSignIn")), el("p", {}, t("mwSignInWhy")),
  el("a", { class: "btn primary big", href: "#signin" }, t("signIn")));

function drawMyWork() {
  const counts = mw.data?.counts;
  const tabs = el("nav", { class: "mw-tabs", "aria-label": t("placeWork") }, Object.entries(MW_TABS).map(([key, [label]]) =>
    el("a", { href: `#mywork/${key}`, class: `${key}${key === mw.tab ? " active" : ""}`, "aria-current": key === mw.tab ? "page" : null },
      el("span", {}, t(label)), counts ? el("b", {}, String(counts[key])) : null)));
  fill($("#myWork"), el("h1", {}, t("placeWork")), tabs, mw.tab === "todo" ? keep("notes", teacherNotes) : null,
    mw.error ? el("p", { class: "error", role: "alert" }, mw.error) : !mw.data ? mwBusy() : mw.tab === "done" ? drawHistory() : drawWaiting());
}

/** What the teacher wrote about a piece of work, newest first. */
function teacherNotes() {
  const box = el("div", {});
  api("/api/student/notes").then((r) => r.json()).then(({ notes }) => {
    const row = (n) => el("li", {}, el("p", {}, n.text), el("small", { class: "muted" }, [n.title, n.teacher, mwLabel(n.day)].filter(Boolean).join(" · ")));
    fill(box, notes.length ? el("section", { class: "work card teacher-notes" }, el("h2", {}, icon("chat"), t("tnTitle")),
      el("ul", {}, notes.slice(0, 3).map(row)),
      notes.length > 3 ? el("details", {}, el("summary", {}, t("mwMore")), el("ul", {}, notes.slice(3).map(row))) : null) : null);
  }).catch(() => {});
  return box;
}

function drawWaiting() {
  const items = mw.data[mw.tab];
  if (!items.length) return mwEmptyCard(MW_TABS[mw.tab][1]);
  return [mw.tab === "overdue" ? el("p", { class: "muted" }, t("mwLateOk")) : null, el("div", { class: "mw-list" }, items.map(workRow))];
}

const mwEmptyCard = (text) => el("div", { class: "card intro" }, el("div", { class: "art" }, icon("check")), el("p", {}, t(text)));

function drawHistory() {
  const filter = el("label", { class: "mw-filter" }, el("span", {}, t("mwShow")),
    el("select", { onchange: (e) => { mw.only = e.target.value; loadHistory(0); } },
      Object.entries(MW_FILTERS).map(([value, label]) => el("option", { value, selected: value === mw.only }, t(label)))));
  if (!mw.done.length) return [mw.data.counts.done ? filter : null, mwEmptyCard("mwNoDone")];
  const groups = [];
  mw.done.forEach((item) => {
    if (groups.at(-1)?.key !== item.period.key) groups.push({ ...item.period, items: [] });
    groups.at(-1).items.push(item);
  });
  const heading = (g) => (g.key === "today" ? t("mwToday") : g.key === "week" ? t("mwWeek") : mwLabel(g));
  return [filter,
    groups.map((g) => el("section", {}, el("h2", { class: "mw-period" }, heading(g)), el("div", { class: "mw-list" }, g.items.map(workRow)))),
    mw.more ? el("button", { class: "btn big mw-more", type: "button", onclick: (e) => { e.currentTarget.disabled = true; loadHistory(mw.done.length); } }, t("mwMore")) : null];
}

async function loadHistory(skip) {
  const only = mw.only;
  try {
    const page = await mwGet(`/done?only=${only}&skip=${skip}`);
    if (only !== mw.only) return;                     // another filter was chosen meanwhile
    Object.assign(mw, { done: skip ? [...mw.done, ...page.done] : page.done, total: page.total, more: page.more, error: "" });
  } catch (err) { mw.error = errorText(err); }
  if (state.view === "mywork") drawMyWork();
}

// ----------------------------------------------------- opening teacher's work

/** #work/<id>: a teacher's reading, quiz or exercises, also when it is from another of the student's classes. */
async function openWork(id) {
  let work = state.work.find((w) => w.id === id);
  if (!work && state.studentToken) {
    try {
      await enterClass((await mwGet(`/work/${encodeURIComponent(id)}`)).class_id);
      work = state.work.find((w) => w.id === id);
    } catch (err) { if ([401, 409].includes(err.status)) return; /* signed out, or an exam began: api() moves on */ }
    if (location.hash !== `#work/${id}`) return;       // the student went elsewhere meanwhile
  }
  if (!work || !unitById(work.unit?.id)) {
    showView("mywork");
    fill($("#myWork"), mwBack("todo"), el("div", { class: "card intro" }, el("p", {}, t("mwGone"))));
    return;
  }
  if (work.kind === "exercises") {
    if (state.unitId !== work.unit.id) setUnit(work.unit.id);
    showView("work");
    renderExerciseWork(work);
    return;
  }
  // Replaced, so that "back" does not come here and open it again.
  history.replaceState(null, "", work.kind === "quiz" ? unitHash(work.unit.id, "quiz", work.id) : unitHash(work.unit.id, "lessons", work.section?.id));
  route();
}

/** The app works in one class at a time: go to the class or group the work is in. */
async function enterClass(classId) {
  if (classId === state.classId) { await loadWork(); return; }
  setStudent(await (await api("/api/student/switch", { method: "POST", body: JSON.stringify({ class_id: classId }) })).json());
  await Promise.all([loadLibrary(), loadContests()]);
}

// ------------------------------------------------------------- looking back

const mwBack = (tab) => el("a", { class: "back-link", href: `#mywork/${tab}` }, icon("left"), el("span", {}, t("placeWork")));

/** #review/<kind>/<id>: one finished piece of work, question by question. */
async function openReview(kind, id) {
  showView("review");
  const box = $("#review"), hash = location.hash;
  if (!state.studentToken) { fill(box, mwSignInCard()); return; }
  const draw = { quiz: quizReview, exercises: exercisesReview, daily: dailyReview, live: liveReview, question: questionReview }[kind];
  if (!draw) { go("#mywork/done"); return; }
  fill(box, mwBack("done"), mwBusy());
  try {
    const data = kind === "live" ? await (await api(`/api/student/live-results/${encodeURIComponent(id)}`)).json() : await mwGet(`/${kind}/${encodeURIComponent(id)}`);
    if (location.hash !== hash) return;
    fill(box, mwBack("done"), draw(data));
    window.scrollTo(0, 0);
  } catch (err) {
    if (location.hash === hash) fill(box, mwBack("done"), el("div", { class: "card intro" }, el("p", {}, errorText(err))));
  }
}

const reviewHead = (d, kind) => el("div", { class: "page-head mw-head" }, el("div", {},
  el("small", { class: "mw-kind" }, `${t(MW_KINDS[kind][1])} · ${t(d.from_teacher ? "mwFromTeacher" : "mwOwn")}`),
  el("h1", {}, workTitle({ ...d, kind })),
  el("p", { class: "muted" }, mwLabel(d.day)),
  d.score ? el("p", { class: "mw-score" }, t("mwScore")(d.score.right, d.score.total)) : null));

/** The questions, with a switch to see only the missed ones when some were missed and some were not. */
function reviewList(items, missed, card) {
  const list = el("div", { class: "review" });
  const draw = (only) => fill(list, items.map((x, i) => (only && !missed(x) ? null : card(x, i))));
  const n = items.filter(missed).length;
  draw(false);
  return [n && n < items.length
    ? el("label", { class: "mw-switch" }, el("input", { type: "checkbox", onchange: (e) => draw(e.target.checked) }), el("span", {}, `${t("mwMissed")} (${n})`))
    : null, list];
}

const reviewMark = (correct) => el("span", { class: `mark${correct ? " ok" : correct === false ? "" : " mw-unmarked"}` },
  icon(correct ? "check" : correct === false ? "x" : "bulb"));

/** Options with the right one and the student's own marked. */
function reviewOptions(options, right, chosen) {
  return options.map((text, j) => {
    const mine = j === chosen, label = j === right ? (mine ? "mwYourRight" : "correctAnswer") : mine ? "yourAnswer" : null;
    return el("div", { class: `opt${j === right ? " correct" : mine ? " wrong" : ""}` }, el("span", {}, inline(text)), label ? el("small", {}, t(label)) : null);
  });
}

/** Said instead of the student's answer when there is none to show. */
const noAnswerNote = (saved, given) => (!saved ? el("p", { class: "muted mw-note" }, t("mwNotSaved")) : given ? null : el("p", { class: "muted mw-note" }, t("mwEmpty")));

function questionReviewCard(q, number) {
  return el("div", { class: "card review-item" },
    el("p", { class: "q-text" }, reviewMark(q.correct), el("span", {}, number ? `${number}. ` : "", inline(q.question))),
    reviewOptions(q.options, q.right, q.chosen),
    noAnswerNote(q.saved, q.chosen !== null),
    q.explanation ? el("p", { class: "explanation" }, inline(q.explanation)) : null,
    q.source ? el("div", {}, sourceBadge(q.source)) : null);
}

function quizReview(d) {
  const again = () => { state.quiz = null; state.quizResult = null; if (state.unitId) renderQuiz(); go(d.again); };
  return [reviewHead(d, "quiz"),
    reviewList(d.questions, (q) => q.correct === false, (q, i) => questionReviewCard(q, i + 1)),
    d.again ? el("div", { class: "mw-again" }, el("button", { class: "btn primary big", type: "button", onclick: again }, icon("refresh"), t("mwQuizAgain")),
      el("small", { class: "muted" }, t("mwQuizAgainNote"))) : null];
}

function exercisesReview(d) {
  const known = d.exercises.filter((x) => x.exercise), old = d.exercises.length - known.length;
  return [reviewHead(d, "exercises"),
    reviewList(known, (x) => x.correct === false, exerciseReviewCard),
    old ? el("p", { class: "muted" }, t("mwOld")(old)) : null,
    d.again ? el("div", { class: "mw-again" }, el("a", { class: "btn primary big", href: d.again }, icon("refresh"), t("mwExercisesAgain"))) : null];
}

/** An exercise as answered. As in the lesson, the right answer of a missed one is shown when asked for. */
function exerciseReviewCard(x) {
  const e = x.exercise, options = e.type === "tf" ? [t("trueL"), t("falseL")] : e.options;
  const rightText = x.right !== null ? options[x.right] : x.right_answer;
  const mine = options.length ? options[x.choice] : x.answer;
  const verdict = x.correct === null ? "compare" : x.sure ? (x.correct ? "correct" : "notQuite") : x.correct ? "agree" : "differs";
  const right = el("div", { class: "mw-right", hidden: !x.correct && x.correct !== null },
    rightText && !x.correct ? el("p", {}, el("b", {}, `${t(x.checked_by === "teacher" || x.sure ? "answerIs" : x.correct === null ? "suggested" : "assistantAnswer")}: `), inline(String(rightText))) : null,
    x.explanation ? el("p", {}, inline(x.explanation)) : null);
  const show = el("button", { class: "btn s", type: "button", onclick: () => { right.hidden = false; show.remove(); } }, t(x.sure ? "showAnswer" : "showAssistant"));
  return el("div", { class: "card review-item" },
    e.context ? el("p", { class: "muted" }, inline(e.context)) : null,
    el("p", { class: "q-text" }, reviewMark(x.sure || x.correct ? x.correct : null), el("span", {}, `${e.label} `, inline(e.question))),
    x.saved ? el("p", {}, el("b", {}, `${t("yourAnswer")}: `), inline(String(mine ?? ""))) : noAnswerNote(false),
    el("p", { class: "muted" }, t(verdict), x.tries > 1 ? ` · ${t("mwTries")(x.tries)}` : ""),
    right,
    right.hidden && right.childNodes.length ? el("div", {}, show) : null);
}

const dailyReview = (d) => [
  el("div", { class: "page-head mw-head" }, el("div", {}, el("h1", {}, t("mwDaily")), el("p", { class: "muted" }, mwLabel(d.day)))),
  el("div", { class: "review" }, questionReviewCard(d))];

/** A live quiz: the place, the podium the class saw, and the student's own answers. */
const liveReview = (d) => [
  el("div", { class: "page-head mw-head" }, el("div", {}, el("small", { class: "mw-kind" }, t("mwLive")), el("h1", {}, d.title),
    el("p", { class: "muted" }, `${d.class_label} · ${mwLabel(d.finished_on)}`),
    el("p", { class: "mw-score" }, `${t("mwScore")(d.correct, d.asked)} · ${t("livePlace")(d.rank, d.players)} · ${t("livePoints")(d.points)}`),
    d.ended_early ? el("p", { class: "muted" }, t("liveEndedEarly")) : null)),
  el("div", { class: "lq-podium" }, d.podium.map((s, i) =>
    el("div", { class: `lq-step p${i + 1}` }, el("span", { class: "lq-place" }, s.rank), el("strong", {}, s.name), el("span", {}, t("livePoints")(s.points))))),
  reviewList(d.questions, (q) => !q.correct, (q, i) => questionReviewCard(
    { question: q.text, options: q.options, right: q.answer_index, chosen: q.my_choice, correct: q.correct, saved: true, explanation: q.explanation }, i + 1))];

const questionReview = (d) => [
  el("div", { class: "page-head mw-head" }, el("div", {}, el("h1", {}, t("mwQuestion")), el("p", { class: "muted" }, mwLabel(d.day)))),
  el("section", { class: "work card teacher-q" }, el("ul", {}, answerItem({ ...d, questions: [d.text] })))];
