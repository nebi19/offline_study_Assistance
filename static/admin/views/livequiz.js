// Live class quiz: set up a game, then run it on the board (projector) while students answer
// on the lab computers. The board asks the server once a second what is happening.

import { api } from "../api.js";
import { busy, ecLabel, empty, field, h, pageHead, select, toast } from "../ui.js";
import { practiceButton } from "./practice.js";
import { myClasses, recall, remember } from "./shared.js";

const MARKS = ["▲", "◆", "●", "■"];   // shape and letter as well as colour, for colour-blind students
const LETTERS = "ABCD";

export async function renderLiveQuiz(gameId) {
  return gameId ? board(gameId) : setup();
}

// ------------------------------------------------------------------- setting up

async function setup() {
  const [classes, { units }] = await Promise.all([myClasses({ groups: true }), api("/school/question-bank/units")]);
  const head = pageHead("Live class quiz", "A quiz game for the whole class: questions on the board, answers from the lab computers, a leaderboard after each question.");
  if (!classes.length) return h("div", {}, head, empty("There are no classes for you yet."));

  const classSel = select("class_id", classes.map((c) => [c.id, c.label]), classes.find((c) => c.id === recall("classId"))?.id || classes[0].id);
  const unitSel = h("select", { name: "unit_id" });
  const note = h("p", { class: "muted small" });
  const countSel = select("count", [5, 10, 15, 20].map((n) => [n, `${n} questions`]), 10);
  const secondsSel = select("seconds", [[10, "10 seconds"], [20, "20 seconds"], [30, "30 seconds"], [60, "1 minute"]], 20);
  const start = h("button", { class: "btn primary big", type: "submit" }, "Start the game");

  const fillUnits = () => {
    const grade = classes.find((c) => c.id === classSel.value)?.grade;
    const mine = units.filter((u) => u.grade === grade);
    const ready = mine.filter((u) => u.ready);
    unitSel.replaceChildren(...mine.map((u) => h("option", { value: u.id, disabled: !u.ready },
      `${u.label} (${u.counts.approved} approved)`)));
    unitSel.value = ready[0]?.id || "";
    start.disabled = !ready.length;
    note.replaceChildren(ready.length
      ? "A unit needs at least 3 approved questions. A game uses each question once."
      : h("span", {}, `No unit for grade ${grade} has 3 approved questions yet. Add or approve some in the `,
          h("a", { class: "link", href: "#/bank" }, "question bank"), "."));
  };
  const past = h("section", { class: "card" });
  classSel.addEventListener("change", () => { remember("classId", classSel.value); fillUnits(); pastGames(past, classSel.value); });
  fillUnits();
  pastGames(past, classSel.value);

  const form = h("form", { class: "card wide", onsubmit: (e) => {
    e.preventDefault();
    busy(start, async () => {
      const game = await api("/school/live-quizzes", { method: "POST", body: {
        class_id: classSel.value, unit_id: unitSel.value, count: Number(countSel.value), seconds: Number(secondsSel.value) } });
      location.hash = `#/play/${game.id}`;
    });
  } },
  h("div", { class: "grid2" }, field("Class", classSel), field("Unit", unitSel), field("Questions", countSel), field("Time for each question", secondsSel)),
  note, h("div", { class: "actions" }, start));

  const how = h("section", { class: "card" }, h("h2", {}, "How it works"),
    h("ol", {},
      h("li", {}, "Show this page on the projector and start the game. A 6-digit code appears."),
      h("li", {}, "Students open the student page, press ", h("strong", {}, "Join the live quiz"), " and type the code."),
      h("li", {}, "Start when everyone has joined. Each question closes when time is up or everybody has answered."),
      h("li", {}, "After each question the class sees the right answer and the top five. Faster right answers score more.")));
  return h("div", {}, head, form, past, how);
}

// ---------------------------------------------------------------- past games

/** Finished games of the class: per question the share of players who were right
 *  (under 35 % is flagged "hard"), and every player's points. */
async function pastGames(box, classId) {
  box.replaceChildren(h("h2", {}, "Past games"), h("p", { class: "muted small" }, "…"));
  const { games } = await api(`/school/live-results?class_id=${encodeURIComponent(classId)}`).catch(() => ({ games: [] }));
  const details = h("div");
  const open = async (id, button) => busy(button, async () => {
    const r = await api(`/school/live-results/${id}`);
    details.replaceChildren(
      h("h3", { class: "past-game" }, r.title, " · ", ecLabel(r.finished_on), " ", practiceButton({ classId, unitId: r.unit_id })),
      h("table", { class: "table compact" },
        h("thead", {}, h("tr", {}, h("th", {}, "No."), h("th", {}, "Question"), h("th", { class: "num" }, "Right"), h("th", {}, ""))),
        h("tbody", {}, r.questions.map((q) => h("tr", {},
          h("td", {}, q.no + 1), h("td", {}, q.text, h("div", { class: "muted small" }, `${LETTERS[q.answer_index]}. `, q.options[q.answer_index])),
          h("td", { class: "num" }, q.percent_correct === null ? "–" : `${q.percent_correct}%`),
          h("td", {}, q.hard ? h("span", { class: "chip bad", title: "Fewer than 35% got it right" }, "Hard") : null))))),
      h("table", { class: "table compact past-game" },
        h("thead", {}, h("tr", {}, h("th", {}, "Place"), h("th", {}, "Name"), h("th", { class: "num" }, "Right answers"), h("th", { class: "num" }, "Points"))),
        h("tbody", {}, r.standings.map((p) => h("tr", {},
          h("td", {}, p.rank), h("td", {}, p.name, p.signed_in ? null : h("span", { class: "muted small" }, " ", "(not signed in)")),
          h("td", { class: "num" }, `${p.correct} / ${r.asked}`), h("td", { class: "num" }, p.points))))));
  });
  box.replaceChildren(h("h2", {}, "Past games"),
    games.length ? h("table", { class: "table compact" },
      h("thead", {}, h("tr", {}, h("th", {}, "Date"), h("th", {}, "Unit"), h("th", { class: "num" }, "Players"),
        h("th", { class: "num" }, "Right"), h("th", { class: "num" }, "Hard questions"), h("th", {}, ""))),
      h("tbody", {}, games.map((g) => h("tr", {},
        h("td", {}, ecLabel(g.finished_on)), h("td", {}, g.title, g.ended_early ? h("span", { class: "muted small" }, " ", "(ended early)") : null),
        h("td", { class: "num" }, g.players), h("td", { class: "num" }, g.average_percent === null ? "–" : `${g.average_percent}%`),
        h("td", { class: "num" }, g.hard), h("td", {}, h("button", { class: "btn small-btn", type: "button", onclick: (e) => open(g.id, e.target) }, "Details"))))))
      : h("p", { class: "muted" }, "No finished games for this class yet."),
    details);
}

// ------------------------------------------------------------------------ the board

async function board(gameId) {
  const root = h("div", { class: "lq-board" });
  const { addresses } = await api("/school/addresses").catch(() => ({ addresses: [] }));
  const local = /^(localhost|127\.|\[::1\])/.test(location.host);
  const address = (local ? addresses[0] : location.origin) || location.origin;
  let game = await api(`/school/live-quizzes/${gameId}`);
  let shown = "";          // what is on the board, so a timer tick does not redraw everything
  let timer = null, deadline = 0;   // the clock runs here between the server's answers

  const call = (path) => busy(null, async () => { game = await api(`/school/live-quizzes/${gameId}${path}`, { method: "POST" }); draw(); });
  const next = () => call("/next");
  const end = () => call("/end");

  const poll = async () => {
    if (!root.isConnected) { clearInterval(timer); return; }
    try {
      game = await api(`/school/live-quizzes/${gameId}`);
      draw();
    } catch (err) {
      if (err.status === 404) { clearInterval(timer); toast(err.message, "bad"); location.hash = "#/play"; }
    }
  };

  const fullscreen = () => (document.fullscreenElement ? document.exitFullscreen() : root.requestFullscreen?.())?.catch?.(() => {});

  function draw() {
    deadline = performance.now() + game.ms_left;
    const key = [game.phase, game.index, game.players, game.answered, game.names.length].join("|");
    if (key === shown) { tick(); return; }   // only the clock moved
    shown = key;
    const top = h("div", { class: "lq-top" },
      h("span", {}, `${game.class_label} · ${game.unit_label}`),
      game.index >= 0 && game.phase !== "finished" ? h("span", {}, `Question ${game.index + 1} of ${game.total}`) : null,
      h("div", { class: "actions" },
        h("button", { class: "btn", type: "button", onclick: fullscreen }, "Full screen"),
        game.phase !== "finished" ? h("button", { class: "btn", type: "button", onclick: (e) => busy(e.target, end) }, "End the game") : null));
    root.replaceChildren(top, ...VIEWS[game.phase]());
    tick();
  }

  function tick() {
    const left = root.querySelector(".lq-timer"), bar = root.querySelector(".lq-bar i");
    const ms = Math.max(0, deadline - performance.now()), seconds = Math.ceil(ms / 1000);
    if (left) { left.textContent = seconds; left.classList.toggle("low", seconds <= 5); }
    if (bar) bar.style.width = `${(ms / 1000 / game.seconds) * 100}%`;
  }

  const options = (q, reveal) => h("div", { class: "lq-options" }, q.options.map((text, i) =>
    h("div", { class: `lq-option lq-opt-${i}${reveal ? (i === q.answer_index ? " right" : " dim") : ""}` },
      h("span", { class: "lq-mark", "aria-hidden": "true" }, MARKS[i]),
      h("span", {}, `${LETTERS[i]}. `, text),
      reveal ? h("span", { class: "lq-count", title: "Students who chose this" }, q.counts[i]) : null)));

  const VIEWS = {
    lobby: () => [
      h("div", { class: "card lq-join" },
        h("p", { class: "lq-explain" }, "On the student page, press ", h("strong", {}, "Join the live quiz"), " and type"),
        h("div", { class: "lq-code", "aria-label": `Code ${game.code.split("").join(" ")}` }, `${game.code.slice(0, 3)} ${game.code.slice(3)}`),
        h("p", { class: "muted" }, "Student page: ", h("strong", {}, address.replace(/^https?:\/\//, "")))),
      h("div", { class: "row" },
        h("h2", {}, game.players === 1 ? "1 student joined" : `${game.players} students joined`),
        h("button", { class: "btn primary big", type: "button", disabled: !game.players, onclick: (e) => busy(e.target, next) }, "Start")),
      h("div", { class: "lq-names", "aria-live": "polite" }, game.names.map((n) => h("span", {}, n))),
    ],
    question: () => [
      h("div", { class: "lq-head" }, h("div", { class: "lq-question grow" }, game.question.text), h("div", { class: "lq-timer", "aria-live": "off" })),
      h("div", { class: "lq-bar" }, h("i")),
      options(game.question, false),
      h("div", { class: "row" },
        h("strong", { "aria-live": "polite" }, `${game.answered} of ${game.players} answered`),
        h("button", { class: "btn", type: "button", onclick: (e) => busy(e.target, next) }, "Show the answer now")),
    ],
    reveal: () => [
      h("div", { class: "lq-question" }, game.question.text),
      options(game.question, true),
      game.question.explanation ? h("p", { class: "lq-explain" }, game.question.explanation) : null,
      h("section", { class: "card" }, h("h2", {}, "Top five"), leaders(game.leaders)),
      h("div", { class: "actions" }, h("button", { class: "btn primary big", type: "button", onclick: (e) => busy(e.target, next) },
        game.index + 1 < game.total ? "Next question" : "See the winners")),
    ],
    finished: () => [
      h("h1", { class: "lq-big", style: "text-align:center" }, game.standings.length ? "The winners" : "The game has ended"),
      podium(game.standings),
      game.standings.length ? h("section", { class: "card" }, h("h2", {}, "Everyone"),
        h("table", { class: "table compact" },
          h("thead", {}, h("tr", {}, h("th", {}, "Place"), h("th", {}, "Name"), h("th", { class: "num" }, "Right answers"), h("th", { class: "num" }, "Points"))),
          h("tbody", {}, game.standings.map((s) => h("tr", {},
            h("td", {}, s.rank), h("td", {}, s.name), h("td", { class: "num" }, `${s.correct} of ${s.of}`), h("td", { class: "num" }, s.score)))))) : null,
      h("div", { class: "actions" },
        h("button", { class: "btn", type: "button", onclick: () => window.print() }, "Print the results"),
        h("a", { class: "btn primary", href: "#/play" }, "New game")),
    ],
  };

  draw();
  timer = setInterval(poll, 1000);
  const clock = setInterval(() => (root.isConnected ? game.phase === "question" && tick() : clearInterval(clock)), 200);
  return root;
}

function leaders(list) {
  return h("ol", { class: "lq-leaders" }, list.map((s) =>
    h("li", {}, h("span", { class: "lq-rank" }, s.rank), h("span", {}, s.name), h("span", { class: "lq-score" }, s.score))));
}

function podium(standings) {
  const top = standings.slice(0, 3);
  return h("div", { class: "lq-podium" }, top.map((s, i) =>
    h("div", { class: `lq-step p${i + 1}` }, h("span", { class: "lq-place" }, ["1st", "2nd", "3rd"][s.rank - 1]),
      h("strong", {}, s.name), h("span", {}, `${s.score} points`))));
}
