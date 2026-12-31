/* Turns the textbook's plain text into lesson blocks and exercise questions.
 * Shared by the student page and the teacher's "choose exercises" form, so both
 * see the same exercises. A classic script: its functions are global. */
"use strict";

// ----------------------------------------------- textbook text → lesson blocks
const RE = {
  junk: [/^Grade\s+\d+\s+Mathematics\s*$/i, /^\[[^a-z]*\]$/, /^[.\s·•…]+$/],
  md: /^#{1,4}\s+(.*)$/,
  secnum: /^\d+(?:\.\d+)+\.?$/,
  numHeading: /^(\d+(?:\.\d+)+)\.?\s+([A-Z][^.?!=]{2,70})$/,
  letterHeading: /^[A-Z]\.\s+[A-Z][^=.?!:,]{2,48}$/,
  exercise: /^(Exercise\s+\d[\d.]*[A-Z]?)\s*:?\s*(.*)$/i,
  review: /^(Review\s+Exercises?\b[^.?!]{0,40})$/i,
  roman: /^(?:I{1,3}|IV|VI{0,3}|IX|X)\s*[.)]?$/,
  optionLine: /^\(?([A-E])\s*[.)]\s*(.*)$/,
  activity: /^((?:Activity|Group\s*Work|Class\s*Activity)\s+\d[\d.]*)\s*:?\s*(.*)$/i,
  definition: /^((?:Definition|Theorem|Rule|Property)\s+\d[\d.]*)\s*:?\s*(.*)$/,
  example: /^(Examples?\s*\d*)\s*(?:[:.]\s*(.*)|$)|^(Example\s+\d+)\s+(.*)$/,
  solution: /^Solutions?\s*(?::\s*(.*)|$)/,
  note: /^(Note|Remember|Remark)\s*[:!]\s*(.*)$/,
  goals: /^By the end of (?:this|these) (?:section|unit|lesson)[^:]*:?\s*(.*)$/i,
  figure: /^(Figure\s+\d[\d.]*)\s*(.*)$/,
  item: /^(\(?[a-z]\)|[a-z]\.|\d{1,2}[.)]|[-•])\s+(.*)$/,
};
// ---- items printed in columns: "a) … c) … e) …" / "b) … d) … f) …"
// OCR sometimes drops the space after "e." ("e.C∪B"); "e.g." is not a marker.
const LETTER_MARK = { ")": /(^|\s)\(?([a-z])\)\s+/g, ".": /(^|\s)([a-z])\.(?![a-z]\.)\s*(?=\S)/g };
const LETTER_LINE = /^\(?([a-z])(?:\)\s|\.(?![a-z]\.)\s*(?=\S))/;
const LONE_NUMBER = /^\d{1,3}$/;

/**
 * One printed row holding several items → one line per item, or null. To leave
 * ordinary sentences alone ("… of x. Find …"), every marker must use the same
 * style as the first and the letters must step evenly: a c e, or a b c.
 */
function splitRow(line) {
  const first = line.match(LETTER_LINE);
  if (!first) return null;
  const style = first[0].trim().slice(-1);
  const marks = [...line.matchAll(LETTER_MARK[style])];
  if (marks.length < 2) return null;
  const letters = marks.map((m) => m[2].charCodeAt(0));
  const step = letters[1] - letters[0];
  if (step < 1 || step > 4 || letters.some((c, k) => k && c - letters[k - 1] !== step)) return null;
  return marks.map((m, k) => line.slice(m.index + m[1].length, k + 1 < marks.length ? marks[k + 1].index : undefined).trim()
    .replace(/^(\(?[a-z][.)])\s*/, "$1 "));                                // "e.C∪B" → "e. C∪B"
}

/**
 * The textbook prints short exercise items in a grid, and the text comes out
 * row by row (a, c, e, then b, d, f). Split each row into items and put the
 * run back in a, b, c order. A bare number between items is half of a printed
 * fraction that cannot be rebuilt, so that item points to the textbook instead.
 */
function splitColumns(lines) {
  const out = [];
  for (let i = 0; i < lines.length; i++) {
    // a row of several items, or one item per line printed column-wise ("a." "c." "b." "d.")
    const grid = splitRow(lines[i]);
    const first = grid || (LETTER_LINE.test(lines[i]) && LETTER_LINE.test(lines[i + 1] || "") ? [lines[i]] : null);
    if (!first) { out.push(lines[i]); continue; }
    const run = [...first];
    let j = i + 1;
    for (; j < lines.length; j++) {
      // inside a grid a bare number is half a fraction; elsewhere it may be the page number
      if (grid && LONE_NUMBER.test(lines[j])) { run[run.length - 1] += " (fraction, see textbook)"; continue; }
      const more = splitRow(lines[j]) || (LETTER_LINE.test(lines[j]) ? [lines[j]] : null);
      if (!more) break;
      run.push(...more);
    }
    const letters = run.map((s) => s.match(LETTER_LINE)[1]);
    if (new Set(letters).size === letters.length) run.sort((a, b) => a.match(LETTER_LINE)[1].localeCompare(b.match(LETTER_LINE)[1]));
    out.push(...run);
    i = j - 1;
  }
  return out;
}

/** OCR spacing: "30. 91" → "30.91", "(9.1) ²" → "(9.1)²". */
const tidyMaths = (text) => text.replace(/(\d)\.\s+(\d)/g, "$1.$2").replace(/([)\d])\s+([²³])/g, "$1$2");

const CLOSES_AFTER_SENTENCE = new Set(["definition", "note", "goals"]);
const KEEPS_ACROSS_PAGES = new Set(["example", "exercise", "activity", "solution"]);

/**
 * The textbook arrives as plain lines per page (some from OCR). Group them into
 * definitions, examples, exercises and so on, so the page is not a wall of text.
 * Anything not recognised stays an ordinary paragraph.
 */
function parseSection(pages) {
  const blocks = [];
  let cur = null, target = null, open = false;

  let pageNow = null;
  const begin = (type, title) => { cur = { type, title, parts: [], page: pageNow }; blocks.push(cur); target = cur.parts; open = false; };
  const inExercise = () => cur && (cur.type === "exercise" || cur.type === "activity") && target === cur.parts;
  const close = () => { cur = null; target = null; open = false; };
  const ensure = () => { if (!cur) begin("text"); };
  const after = (line) => {
    const ends = /[.?!]["”)]?$/.test(line);
    open = !(ends && line.length < 60);
    if (ends && cur && CLOSES_AFTER_SENTENCE.has(cur.type) && target === cur.parts) close();
  };
  const addText = (line) => {
    ensure();
    const last = target[target.length - 1];
    if (open && last?.kind === "p") last.text += " " + line;
    else if (open && last?.kind === "list") last.items[last.items.length - 1].text += " " + line;
    else target.push({ kind: "p", text: line });
    after(line);
  };
  // "= 16.2" pushed onto its own line (after the next question) by a superscript:
  // give it back to the last item that is still missing its "= …".
  const attachEquals = (line) => {
    for (let p = target.length - 1; p >= 0; p--) {
      const items = target[p].kind === "list" ? target[p].items : [];
      for (let k = items.length - 1; k >= 0; k--) {
        if (!items[k].text.includes("=") && /[²³)\]]$/.test(items[k].text)) { items[k].text += " " + tidyMaths(line); return true; }
      }
    }
    return false;
  };
  const addItem = (marker, text) => {
    text = tidyMaths(text);
    ensure();
    const last = target[target.length - 1];
    if (last?.kind === "list") last.items.push({ marker, text }); else target.push({ kind: "list", items: [{ marker, text }] });
    after(text);
  };
  const heading = (text) => { close(); blocks.push({ type: "heading", text }); };

  for (const pg of pages) {
    pageNow = pg.page ?? null;
    if (pg.page !== null && pg.page !== undefined) {
      if (cur && KEEPS_ACROSS_PAGES.has(cur.type)) { target.push({ kind: "page", page: pg.page }); open = false; }
      else { close(); blocks.push({ type: "page", page: pg.page }); }
    }
    const lines = splitColumns(pg.text.split("\n").map((s) => s.trim()).filter(Boolean));
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i];
      let m;
      if (RE.junk.some((re) => re.test(line)) || line === String(pg.page)) continue;
      if ((m = line.match(RE.md))) heading(m[1]);
      else if (RE.secnum.test(line) && lines[i + 1] && /^[A-Z]/.test(lines[i + 1]) && lines[i + 1].length < 70) {
        heading(`${line.replace(/\.$/, "")} ${lines[++i]}`);
      }
      else if ((m = line.match(RE.numHeading))) heading(`${m[1]} ${m[2]}`);
      else if ((m = line.match(RE.exercise))) { begin("exercise", m[1].replace(/\.$/, "")); if (m[2]) addText(m[2]); }
      else if ((m = line.match(RE.review))) begin("exercise", m[1]);
      else if (inExercise() && RE.roman.test(line)) open = false;                       // "I.", "II." part numbers
      else if (inExercise() && /^=\s*\S/.test(line) && attachEquals(line)) open = false;
      else if (inExercise() && (m = line.match(RE.optionLine))) { target.push({ kind: "opt", letter: m[1], text: m[2] }); open = false; }
      else if ((m = line.match(RE.activity))) { begin("activity", m[1].replace(/\.$/, "")); if (m[2]) addText(m[2]); }
      else if ((m = line.match(RE.definition))) { begin("definition", m[1].replace(/\.$/, "")); if (m[2]) addText(m[2]); }
      else if ((m = line.match(RE.example))) { begin("example", m[1] || m[3]); if (m[2] || m[4]) addText(m[2] || m[4]); }
      else if ((m = line.match(RE.solution))) {
        if (cur?.type === "example") { cur.solution = []; target = cur.solution; open = false; } else begin("solution");
        if (m[1]) addText(m[1]);
      }
      else if ((m = line.match(RE.note))) { begin("note", m[1]); if (m[2]) addText(m[2]); }
      else if ((m = line.match(RE.goals))) { begin("goals"); if (m[1]) addText(m[1]); }
      else if ((m = line.match(RE.figure))) { ensure(); target.push({ kind: "figure", label: m[1], caption: m[2], page: pg.page }); open = false; }
      else if (RE.letterHeading.test(line) && !(cur && KEEPS_ACROSS_PAGES.has(cur.type))) heading(line);
      else if ((m = line.match(RE.item))) addItem(/^[-•]$/.test(m[1]) ? "•" : m[1], m[2]);
      else addText(line);
    }
  }
  return blocks.filter((b) => b.type === "heading" || b.type === "page" || b.parts.length || b.solution?.length);
}

// ------------------------------------------------- exercises you can answer
/** "… true? A. x B. y C. z" → the question and its options. */
function splitOptions(text) {
  const found = [];
  let from = 0;
  for (const letter of "ABCDE") {
    const re = new RegExp(`(?:^|\\s)\\(?${letter}\\s*[.)]\\s*`, "g");
    re.lastIndex = from;
    const m = re.exec(text);
    if (!m) break;
    found.push([m.index, re.lastIndex]);
    from = re.lastIndex;
  }
  if (found.length < 3) return { stem: text, options: [] };
  return {
    stem: text.slice(0, found[0][0]).trim(),
    options: found.map(([, end], k) => text.slice(end, k + 1 < found.length ? found[k + 1][0] : undefined).trim()),
  };
}

const NEEDS_PICTURE = /\b(venn|diagram|figure|shown|shaded|graph|number line|table|draw|sketch|picture|below|above|see textbook)\b/i;
const IS_TRUE_FALSE = /\btrue\b[\s\S]*\bfalse\b/i;

/**
 * Turn an exercise block into instructions and questions. A question is
 * multiple choice (options found in the text), true/false (the instruction
 * says so) or open (the student types an answer).
 */
function exerciseEntries(block) {
  const tokens = [];
  let page = block.page;
  for (const part of block.parts) {
    if (part.kind === "p") tokens.push({ t: "p", text: part.text });
    else if (part.kind === "list") part.items.forEach((it) => tokens.push({ t: "item", marker: it.marker, text: it.text }));
    else if (part.kind === "opt") tokens.push({ t: "opt", text: part.text });
    else if (part.kind === "page") tokens.push({ t: "page", page: part.page });
    else tokens.push({ t: "part", part });
  }
  const entries = [];
  let instruction = "", tf = false, stem = null, last = null;
  const question = (marker, text, context, isTF) => {
    const { stem: body, options } = splitOptions(text);
    last = { kind: "q", label: marker, text: body, options, tf: isTF, context, page };
    entries.push(last);
  };
  tokens.forEach((tok, i) => {
    if (tok.t === "page") page = tok.page;
    else if (tok.t === "part") entries.push({ kind: "part", part: tok.part });
    else if (tok.t === "opt") {
      if (last) last.options.push(tok.text); else entries.push({ kind: "text", text: tok.text });
    } else if (tok.t === "p") {
      const inline = splitOptions(tok.text);
      if (last && inline.options.length && !inline.stem) last.options.push(...inline.options);
      else if (last && !last.options.length && inline.options.length) { last.text += ` ${inline.stem}`; last.options.push(...inline.options); }
      else { instruction = tok.text; tf = IS_TRUE_FALSE.test(tok.text); stem = null; last = null; entries.push({ kind: "text", text: tok.text }); }
    } else if (/^\d/.test(tok.marker)) {
      const next = tokens[i + 1];
      if (next?.t === "item" && !/^\d/.test(next.marker)) {                 // "1. For each of these …" + a. b. c.
        stem = { text: tok.text, tf: IS_TRUE_FALSE.test(tok.text) };
        last = null;
        entries.push({ kind: "text", text: tok.text, label: tok.marker });
      } else { stem = null; question(tok.marker, tok.text, instruction, tf); }
    } else question(tok.marker, tok.text, stem ? stem.text : instruction, stem ? stem.tf : tf);
  });
  for (const q of entries) {
    if (q.kind !== "q") continue;
    q.options = q.options.filter(Boolean);
    if (q.options.length >= 2) q.type = "choice";
    else if (NEEDS_PICTURE.test(q.text) || q.text.replace(/[^\p{L}\p{N}]/gu, "").length < 2) q.type = "see";
    else if (q.tf) q.type = "tf";
    else q.type = "open";
    if (q.type !== "choice") q.options = [];
  }
  return entries;
}

/** The options of a question as they are sent to the server (always in English). */
const checkOptions = (q) => (q.type === "tf" ? ["True", "False"] : q.options);

/** Every question of a section the app can check: [{ group, context, label, question, type, options, page }]. */
function sectionExercises(pages) {
  return parseSection(pages).filter((b) => b.type === "exercise" || b.type === "activity").flatMap((b) =>
    exerciseEntries(b).filter((e) => e.kind === "q" && e.type !== "see" && e.text.length <= 1200 && e.text.trim().length > 1)
      .map((q) => ({ group: b.title.slice(0, 80), context: q.context.slice(0, 600), label: q.label, question: q.text, type: q.type,
        options: checkOptions(q).slice(0, 6), page: q.page ?? null })));
}
