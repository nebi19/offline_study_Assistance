// Smart review: questions the student missed (quizzes, contests, exercises) come back after 1, 3 and 7 days,
// mixed across topics. The server decides which are due; this page asks them one at a time.
// Plain script, loaded before app.js: it uses app.js's helpers (el, fill, t, api, go, state) when called.

const smart = { who: "", data: null, at: 0, right: 0, answered: 0, result: null, choice: null, busy: false, error: "" };

const smartGet = async () => (await api("/api/student/review")).json();

/** The way into today's set, on Home and Practice. ``always`` true: also says when there is nothing today. */
function smartReviewCard(always = false) {
  const box = el("div", {});
  if (!state.studentToken) return box;
  smartGet().then((r) => {
    const n = r.items.length;
    if (!n && !(always && (r.later || r.learned))) return;
    fill(box, el("a", { class: "row-link card smart-card", href: "#smartreview" }, icon("refresh"),
      el("span", { class: "grow" }, el("strong", {}, t("srTitle")),
        el("small", { class: "muted" }, n ? t("srHint")(n) : smartRest(r))),
      n ? el("span", { class: "chip accented" }, String(n)) : null, icon("right")));
  }).catch(() => {});
  return box;
}

const smartRest = (r) => [r.later ? t("srLater")(r.later) : "", r.learned ? t("srLearned")(r.learned) : ""].filter(Boolean).join(" ");

/** #smartreview */
async function openSmartReview() {
  const redraw = state.view === "smartreview" && smart.who === state.studentToken && smart.data;
  showView("smartreview");
  if (!state.studentToken) {
    fill($("#smartReview"), el("h1", {}, t("srTitle")), el("div", { class: "card intro" }, el("p", {}, t("srSignIn")),
      el("a", { class: "btn primary", href: "#signin" }, t("signIn"))));
    return;
  }
  if (redraw) { drawSmart(); return; }         // another language: stay at the same question
  await loadSmart();
}

async function loadSmart() {
  Object.assign(smart, { who: state.studentToken, data: null, at: 0, right: 0, answered: 0, result: null, choice: null, busy: false, error: "" });
  drawSmart();
  try { smart.data = await smartGet(); } catch (err) { smart.error = errorText(err); }
  if (state.view === "smartreview") drawSmart();
}

function drawSmart() {
  const head = [el("a", { class: "back-link", href: "#practice" }, icon("left"), el("span", {}, t("placePractice"))), el("h1", {}, t("srTitle"))];
  const page = (...rest) => fill($("#smartReview"), head, rest);
  if (!smart.data) return page(smart.error ? el("p", { class: "error", role: "alert" }, smart.error) : mwBusy());
  const { items } = smart.data;
  if (!items.length) {
    return page(el("div", { class: "card intro" }, el("div", { class: "art" }, icon("check")), el("h2", {}, t("srNone")),
      el("p", {}, smartRest(smart.data)), el("p", { class: "muted" }, t("srHow"))));
  }
  if (smart.at >= items.length) return page(smartEnd(items));
  const item = items[smart.at];
  return page(el("p", { class: "muted" }, t("srHow")),
    el("div", { class: "quiz-top" }, el("span", {}, t("cardOf")(smart.at + 1, items.length)),
      el("div", { class: "bar" }, el("i", { style: `width:${(smart.at / items.length) * 100}%` }))),
    el("section", { class: "card smart-question" },
      el("small", { class: "muted" }, item.unit ? `${t("unit")} ${item.unit.number}: ${item.unit.title}` : ""),
      item.kind === "question" ? smartChoice(item) : smartExercise(item)));
}

const smartNext = () => { Object.assign(smart, { at: smart.at + 1, result: null, choice: null, error: "" }); drawSmart(); window.scrollTo(0, 0); };
const smartNextButton = (label = smart.at + 1 < smart.data.items.length ? "srNext" : "srLast", cls = "btn primary big") =>
  el("button", { class: cls, type: "button", onclick: smartNext }, t(label), icon("right"));

/** A quiz or contest question: marked at once, with its explanation. */
function smartChoice(item) {
  const r = smart.result;
  const answer = async (choice) => {
    if (smart.busy) return;
    Object.assign(smart, { busy: true, choice, error: "" });
    drawSmart();
    try {
      smart.result = await (await api(`/api/student/review/${encodeURIComponent(item.id)}`, { method: "POST", body: JSON.stringify({ choice }) })).json();
      smart.answered += 1;
      smart.right += smart.result.correct ? 1 : 0;
    } catch (err) { smart.error = errorText(err); }
    smart.busy = false;
    if (state.view === "smartreview") drawSmart();
  };
  return [el("p", { class: "smart-text" }, inline(item.question)),
    el("div", { class: "contest-opts" }, item.options.map((option, i) => {
      const mark = r ? (i === r.right ? " right" : i === smart.choice ? " wrong" : " dim") : i === smart.choice ? " picked" : "";
      return el("button", { class: `contest-opt${mark}`, type: "button", disabled: !!r || smart.busy, onclick: () => answer(i) },
        el("span", { class: "contest-letter" }, "ABCDEFGHIJ"[i]), el("span", {}, inline(option)));
    })),
    smart.error ? [el("p", { class: "error", role: "alert" }, smart.error), smartNextButton("srSkip", "btn")] : null,
    r ? el("div", { class: `q-feedback ${r.correct ? "ok" : "no"}`, role: "status" },
      el("strong", {}, icon(r.correct ? "check" : "x"), t(r.correct ? "correct" : "notQuite")),
      r.explanation ? el("p", {}, inline(r.explanation)) : null,
      el("small", {}, t(r.learned ? "srNowLearned" : "srSoon"))) : null,
    r ? smartNextButton() : null];
}

/** A textbook exercise: answered in the same box as in the lesson. */
function smartExercise(item) {
  if (smart.box?.id !== item.id || smart.box.lang !== state.lang) {
    const next = el("div", {}, smartNextButton("srSkip", "btn"));
    let first = true;
    const node = questionBox({ kind: "q", label: item.label, text: item.question, options: item.options, type: item.type, context: item.context,
      page: item.page, sectionId: item.section_id, unitId: item.unit.id, fresh: true,
      onChecked: (r) => {
        if (first) { smart.answered += 1; smart.right += r.correct ? 1 : 0; }     // trying again does not count twice
        first = false;
        fill(next, smartNextButton());
      } });
    smart.box = { id: item.id, lang: state.lang, node: el("div", {}, item.context ? el("p", { class: "q-instruction" }, inline(item.context)) : null, node, next) };
  }
  return smart.box.node;
}

function smartEnd(items) {
  const more = smart.data.due - items.length;
  return el("div", { class: "card intro" }, el("div", { class: "art" }, icon("star")), el("h2", {}, t("srDone")),
    smart.answered ? el("p", {}, t("srScore")(smart.right, smart.answered)) : null,
    more > 0 ? [el("p", {}, t("srMore")(more)), el("button", { class: "btn primary big", type: "button", onclick: loadSmart }, t("srAgain"))] : null,
    el("a", { class: more > 0 ? "btn" : "btn primary big", href: "#" }, t("placeHome")));
}
