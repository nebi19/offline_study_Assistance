// Gradebook: fast mark entry with the keyboard, the assessment plan, and class results.

import { api, can, session } from "../api.js";
import { busy, confirmDialog, empty, field, formDialog, h, input, pageHead, select, toast } from "../ui.js";
import { classTabs, currentYear, download, myClasses, pickClass, recall, remember } from "./shared.js";

const STATUS = { open: ["", "Open"], submitted: ["accent-chip", "Submitted"], locked: ["good", "Locked"] };
const SUGGESTED = [["Classwork", 10, 10], ["Quizzes", 15, 15], ["Mid-semester test", 25, 25], ["Final exam", 50, 50]];
const fmt = (n) => (n === null || n === undefined ? "" : String(Math.round(n * 100) / 100));

export async function renderMarks(classId, subjectId, termId) {
  const [classes, year] = await Promise.all([myClasses(), currentYear()]);
  if (!classes.length || !year) return h("div", {}, pageHead("Marks"), empty("There are no classes for you yet."));
  const section = pickClass(classes, classId);
  const { subjects } = await api(`/school/classes/${section.id}/gradebook`);
  const box = h("div", {});
  if (!subjects.length) {
    box.append(pageHead("Marks", section.label), classTabs(classes, section.id, "marks"), empty("You do not teach a subject in this class. The administrator assigns subjects on the Staff page."));
    return box;
  }
  const term = year.terms.find((t) => t.id === (termId || recall("termId"))) || year.terms[0];
  const all = can("marks.lock") || section.homeroom_staff_id === session.me.id;
  const wanted = subjectId || recall("subjectId");
  const showResults = wanted === "all" && all;
  const subject = subjects.find((s) => s.id === wanted) || subjects.find((s) => s.can_edit) || subjects[0];
  remember("termId", term.id);
  remember("subjectId", showResults ? "all" : subject.id);
  const go = (s, t) => { location.hash = `#/marks/${section.id}/${s}/${t}`; };
  const pickers = h("div", { class: "row wrap period no-print" },
    field("Subject", select("subject", [...subjects.map((s) => [s.id, s.name_en]), ...(all ? [["all", "All subjects (results)"]] : [])], showResults ? "all" : subject.id,
      { onchange: (e) => go(e.target.value, term.id) })),
    field("Term", select("term", year.terms.map((t) => [t.id, t.name]), term.id, { onchange: (e) => go(showResults ? "all" : subject.id, e.target.value) })));
  box.append(pageHead("Marks", `${section.label} · ${showResults ? "All subjects" : subject.name_en} · ${term.name}`), classTabs(classes, section.id, "marks"), pickers,
    showResults ? await resultsCard(section, term) : await markList(section, subject, term));
  return box;
}

async function markList(section, subject, term) {
  const url = `/school/classes/${section.id}/marks/${subject.id}/${term.id}`;
  let m = await api(url);
  const box = h("div", {});
  const redraw = (data) => { if (data) m = data; box.replaceChildren(...draw()); };

  // ------------------------------------------------------------------ saving
  const pending = new Map();
  let timer = null, saving = Promise.resolve();
  const saved = h("span", { class: "muted small", role: "status" });
  const flush = () => {
    clearTimeout(timer);
    if (!pending.size) return saving;
    const marks = [...pending.values()];
    pending.clear();
    saved.textContent = "Saving…";
    saving = saving.then(async () => {
      try {
        m = await api(url, { method: "PUT", body: { marks: marks.map(({ student_id, component_id, value }) => ({ student_id, component_id, value })) } });
        saved.textContent = "All marks saved";
        updateTotals();
      } catch (err) {
        saved.textContent = "Not saved";
        toast(err.message, "bad");
        marks.forEach((x) => { const key = `${x.student_id}|${x.component_id}`; if (!pending.has(key)) pending.set(key, x); });
        if (err.status) marks.forEach((x) => x.el.classList.add("invalid"));  // the server refused; a lost connection is retried with the next edit
      }
    });
    return saving;
  };
  const updateTotals = () => m.rows.forEach((r) => {
    const cell = box.querySelector(`[data-total="${r.student_id}"]`);
    if (cell) cell.replaceChildren(...totalCell(r));
  });
  const totalCell = (r) => [h("strong", {}, r.total === null ? "–" : fmt(r.total)), r.missing ? h("small", { class: "warn-text" }, ` ${r.missing} missing`) : ""];

  function cell(row, r, c, col) {
    const mark = r.cells[c.id], fromQuiz = mark?.source === "quiz";
    const done = r.quizzes_done[c.id];
    const hint = c.quizzes.length ? (fromQuiz ? "From app quizzes. Type a mark to replace it." : `${done || 0} of ${c.quizzes.length} quizzes done`) : "";
    if (!m.can_edit) return h("td", { class: `num ${fromQuiz ? "from-quiz" : ""}`, title: hint }, mark ? fmt(mark.score) : h("span", { class: "warn-text" }, "–"));
    const el = h("input", { class: `mark-input ${fromQuiz ? "from-quiz" : ""}`, inputmode: "decimal", maxlength: 7, autocomplete: "off", value: mark ? fmt(mark.score) : "",
      placeholder: c.quizzes.length && !mark ? `${done || 0}/${c.quizzes.length}` : "", title: hint,
      "aria-label": `${r.full_name}, ${c.name}, out of ${fmt(c.max_mark)}`, dataset: { row, col } });
    el.addEventListener("focus", () => el.select());
    el.addEventListener("input", () => {
      const text = el.value.trim().replace(",", "."), n = Number(text);
      const ok = text === "" || (Number.isFinite(n) && n >= 0 && n <= c.max_mark);
      el.classList.toggle("invalid", !ok);
      el.classList.remove("from-quiz");
      const key = `${r.student_id}|${c.id}`;
      if (ok) pending.set(key, { student_id: r.student_id, component_id: c.id, value: text, el }); else pending.delete(key);
      saved.textContent = ok ? "" : `A mark for ${c.name} is a number from 0 to ${fmt(c.max_mark)}`;
      clearTimeout(timer);
      timer = setTimeout(flush, 1200);
    });
    el.addEventListener("keydown", (e) => {
      const step = { Enter: [1, 0], ArrowDown: [1, 0], ArrowUp: [-1, 0] }[e.key]
        || (e.key === "ArrowLeft" && el.selectionStart === 0 ? [0, -1] : e.key === "ArrowRight" && el.selectionEnd === el.value.length ? [0, 1] : null);
      if (!step) return;
      e.preventDefault();
      box.querySelector(`input.mark-input[data-row="${row + step[0]}"][data-col="${col + step[1]}"]`)?.focus();
    });
    el.addEventListener("blur", () => { if (el.classList.contains("invalid")) return; flush(); });
    return h("td", { class: "num" }, el);
  }

  const setStatus = (status, question, ok) => async (e) => {
    const btn = e.target;
    await flush();
    if (question && !(await confirmDialog(question, ok))) return;
    await busy(btn, async () => { redraw(await api(`${url}/status`, { method: "POST", body: { status } })); toast("Done"); });
  };

  function draw() {
    if (!m.components.length) {
      return [h("div", { class: "empty card" }, h("p", { class: "muted" }, `No assessment plan for ${subject.name_en}, grade ${section.grade}, ${term.name} yet.`),
        m.can_lock ? h("button", { class: "btn primary", onclick: editPlan }, "Make the plan") : h("p", { class: "muted small" }, "The academic lead or director makes it."))];
    }
    const [cls, label] = STATUS[m.status];
    const missing = m.missing ? `${m.missing} mark${m.missing > 1 ? "s are" : " is"} missing. ` : "";
    return [
      h("section", { class: "card mark-head" },
        h("div", { class: "row wrap" }, h("span", { class: `chip ${cls}` }, label), saved, h("span", { class: "grow" }),
          h("div", { class: "actions no-print" },
            m.can_lock && m.status === "open" ? h("button", { class: "btn", onclick: editPlan }, "Assessment plan") : null,
            h("button", { class: "btn", onclick: (e) => busy(e.target, async () => { await flush(); await download(`${url}/export.xlsx`); }) }, "Excel"),
            h("button", { class: "btn", onclick: () => window.print() }, "Print"),
            m.can_edit ? h("button", { class: "btn", onclick: importDialog }, "Import") : null,
            m.can_edit ? h("button", { class: "btn primary", onclick: setStatus("submitted", `${missing}After you submit, only the academic lead can reopen these marks.`, "Submit") }, "Submit marks") : null,
            m.can_lock && m.status !== "open" ? h("button", { class: "btn", onclick: setStatus("open", "The teacher can then change marks again.", "Reopen") }, "Reopen") : null,
            m.can_lock && m.status === "submitted" ? h("button", { class: "btn primary", onclick: setStatus("locked", `${missing}Lock these marks as final?`, "Lock") }, "Lock marks") : null)),
        m.can_edit ? h("p", { class: "muted small no-print" }, "Type a mark and press Enter for the next student. Arrow keys move between cells. Marks save by themselves.") : null),
      m.rows.length ? h("section", { class: "card flush" }, h("div", { class: "scroll" }, h("table", { class: "table compact marks" },
        h("thead", {}, h("tr", {}, h("th", {}, "No."), h("th", {}, "Name"), m.components.map((c) => h("th", { class: "num" }, c.name,
          h("small", {}, `out of ${fmt(c.max_mark)} · ${fmt(c.weight)}%`),
          m.can_edit && m.class_quizzes.length ? h("button", { class: "link no-print", onclick: () => quizDialog(c) }, c.quizzes.length ? `${c.quizzes.length} app quiz${c.quizzes.length > 1 ? "zes" : ""}` : "Use app quizzes") : null)),
          h("th", { class: "num" }, "Total", h("small", {}, "out of 100")))),
        h("tbody", {}, m.rows.map((r, i) => h("tr", {}, h("td", { class: "num" }, r.roster_no), h("td", {}, r.full_name),
          m.components.map((c, j) => cell(i, r, c, j)), h("td", { class: "num", dataset: { total: r.student_id } }, totalCell(r)))))))) : empty("This class has no students yet."),
    ];
  }

  function quizDialog(c) {
    formDialog(`App quizzes for ${c.name}`, [
      h("p", { class: "muted small" }, "A student's mark is the average of their best attempt at each chosen quiz. It appears once they have done all of them."),
      m.class_quizzes.map((q) => h("label", { class: "check" },
        h("input", { type: "checkbox", name: "quizzes", value: q.id, checked: c.quizzes.includes(q.id), dataset: { multi: "1" } }), h("span", {}, q.title))),
    ], async (d) => {
      await flush();
      redraw(await api(`${url}/quizzes`, { method: "PUT", body: { component_id: c.id, assignment_ids: d.quizzes || [] } }));
    });
  }

  function editPlan() {
    const rows = h("div", { class: "plan-rows" });
    const sum = h("p", { class: "small" });
    const total = () => {
      const t = [...rows.querySelectorAll("[data-weight]")].reduce((n, el) => n + (Number(el.value) || 0), 0);
      sum.textContent = `Weights add up to ${fmt(t)}%${Math.abs(t - 100) < 0.01 ? "" : " (must be 100%)"}`;
      sum.className = `small ${Math.abs(t - 100) < 0.01 ? "good-text" : "bad-text"}`;
    };
    const add = (id, name, weight, max) => {
      const row = h("div", { class: "plan-row", dataset: { id } },
        h("input", { "aria-label": "Name", value: name, maxlength: 40, required: true, placeholder: "e.g. Test 1" }),
        h("input", { "aria-label": "Weight in percent", type: "number", min: 0.5, max: 100, step: "any", value: weight, required: true, dataset: { weight: "1" }, oninput: total }),
        h("input", { "aria-label": "Highest mark", type: "number", min: 1, max: 1000, step: "any", value: max, required: true }),
        h("button", { class: "chip-x", type: "button", "aria-label": `Remove ${name}`, onclick: () => { row.remove(); total(); } }, "×"));
      rows.append(row);
      total();
    };
    (m.components.length ? m.components.map((c) => [c.id, c.name, c.weight, c.max_mark]) : SUGGESTED.map((s) => ["", ...s])).forEach((r) => add(...r));
    formDialog(`Assessment plan · ${subject.name_en}, grade ${section.grade}`, [
      h("p", { class: "muted small" }, `For every grade ${section.grade} class in ${term.name}.`, m.components.length ? "" : " This is only an example: use your school's own weights."),
      h("div", { class: "plan-row plan-labels small muted" }, h("span", {}, "Assessment"), h("span", {}, "Weight %"), h("span", {}, "Marked out of"), h("span", {})),
      rows, h("button", { class: "link", type: "button", onclick: () => add("", "", "", 10) }, "+ Add another"), sum,
    ], async () => {
      await flush();
      await api("/school/gradebook/plan", { method: "PUT", body: { subject_id: subject.id, grade: section.grade, term_id: term.id,
        components: [...rows.children].map((r) => { const [n, w, x] = r.querySelectorAll("input"); return { id: r.dataset.id || null, name: n.value, weight: Number(w.value), max_mark: Number(x.value) }; }) } });
      toast("Plan saved");
      redraw(await api(url));
    });
  }

  function importDialog() {
    const report = h("div", {});
    let file = null, ok = false;
    const send = (commit) => api(`${url}/import?commit=${commit}`, { method: "POST", body: file, headers: { "Content-Type": "application/octet-stream" } });
    const chooser = h("input", { type: "file", accept: ".xlsx", required: true, onchange: () => busy(null, async () => {
      file = chooser.files[0];
      ok = false;
      report.replaceChildren();
      if (!file) return;
      const r = await send(false);
      ok = r.ok;
      const bad = r.rows.filter((x) => x.errors.length);
      report.replaceChildren(h("p", { class: r.ok ? "good-text" : "error" }, r.ok ? `${r.changes} marks will change (${r.columns.join(", ")}).` : "Nothing was saved. Fix these and choose the file again:"),
        h("ul", { class: "small" }, bad.slice(0, 20).map((x) => h("li", {}, `Line ${x.line}: ${x.errors.join("; ")}`))));
    }) });
    formDialog("Import marks from Excel", [
      h("ol", { class: "steps" }, h("li", {}, "Press Excel to download this mark list."), h("li", {}, "Fill in the marks and save it as an Excel file."), h("li", {}, "Choose the file here. Empty cells change nothing.")),
      chooser, report,
    ], async () => {
      if (!ok) throw new Error("Choose a file without mistakes first");
      const r = await send(true);
      toast(`${r.changes} marks saved`);
      redraw(await api(url));
    }, "Save marks");
  }

  window.addEventListener("hashchange", flush, { once: true });
  redraw();
  return box;
}

async function resultsCard(section, term) {
  const r = await api(`/school/classes/${section.id}/results/${term.id}`);
  if (!r.subjects.length) return empty("No subject has an assessment plan this term yet.");
  return h("section", { class: "card flush" },
    h("div", { class: "row wrap pad no-print" }, h("p", { class: "muted small grow" }, "Totals are out of 100. The average appears when a student has every mark in every subject."),
      h("button", { class: "btn", onclick: () => window.print() }, "Print"),
      h("button", { class: "btn", onclick: (e) => busy(e.target, () => download(`/school/classes/${section.id}/results/${term.id}/export.xlsx`)) }, "Excel"),
      h("a", { class: "btn primary", href: `#/reports/${section.id}/${term.id}` }, "Report cards")),
    h("div", { class: "scroll" }, h("table", { class: "table compact" },
      h("thead", {}, h("tr", {}, h("th", {}, "No."), h("th", {}, "Name"), r.subjects.map((s) => h("th", { class: "num" }, s.name_en)), h("th", { class: "num" }, "Average"))),
      h("tbody", {}, r.rows.map((x) => h("tr", {}, h("td", { class: "num" }, x.roster_no), h("td", {}, x.full_name),
        r.subjects.map((s) => h("td", { class: "num" }, x.totals[s.id] === null ? "–" : fmt(x.totals[s.id]))),
        h("td", { class: "num" }, x.average === null ? "–" : h("strong", {}, fmt(x.average)))))))));
}
