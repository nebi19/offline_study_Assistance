// Small DOM helpers. Text always goes in through textContent, never as HTML.

import { MONTHS_AM, language, tr } from "./i18n.js";

export function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs || {})) {
    if (value === undefined || value === null || value === false) continue;
    if (key === "class") el.className = value;
    else if (key === "dataset") Object.assign(el.dataset, value);
    else if (key.startsWith("on") && typeof value === "function") el.addEventListener(key.slice(2), value);
    else if (key === "value") el.value = value;
    else if (value === true) el.setAttribute(key, "");
    else el.setAttribute(key, ["placeholder", "aria-label", "title"].includes(key) ? tr(value) : value);
  }
  append(el, children);
  return el;
}

function append(el, children) {
  for (const child of children.flat(Infinity)) {
    if (child === null || child === undefined || child === false) continue;
    el.append(child instanceof Node ? child : document.createTextNode(tr(String(child))));
  }
}

export function mount(target, ...children) {
  target.replaceChildren();
  append(target, children);
}

export function toast(message, kind = "good") {
  const box = document.getElementById("toasts");
  const el = h("div", { class: `toast ${kind}`, role: kind === "bad" ? "alert" : "status" }, message);
  box.append(el);
  while (box.children.length > 3) box.firstElementChild.remove();
  setTimeout(() => el.classList.add("leaving"), 3600);
  setTimeout(() => el.remove(), 4000);
}

/** Run an async action from a button or form: disable it meanwhile, report errors. */
export async function busy(button, action) {
  if (button) button.disabled = true;
  try {
    return await action();
  } catch (err) {
    toast(err.message || String(err), "bad");
    return undefined;
  } finally {
    if (button) button.disabled = false;
  }
}

export function formData(form) {
  const out = {};
  for (const el of form.elements) {
    if (!el.name || el.disabled) continue;
    if (el.type === "checkbox") {
      if (el.dataset.multi) (out[el.name] ||= []).push(...(el.checked ? [el.value] : []));
      else out[el.name] = el.checked;
    } else if (el.type === "radio") {
      if (el.checked) out[el.name] = el.value;
    } else {
      out[el.name] = el.value.trim();
    }
  }
  return out;
}

export const field = (label, input, hint) =>
  h("label", { class: "field" }, h("span", { class: "label" }, label), input, hint ? h("small", { class: "muted" }, hint) : null);

export const input = (name, attrs = {}) => h("input", { name, ...attrs });

export function select(name, options, selected, attrs = {}) {
  return h("select", { name, ...attrs },
    options.map(([value, label]) => h("option", { value, selected: String(value) === String(selected ?? "") }, label)));
}

export function pageHead(title, subtitle, ...actions) {
  return h("div", { class: "page-head" },
    h("div", {}, h("h1", {}, title), subtitle ? h("p", { class: "muted" }, subtitle) : null),
    actions.length ? h("div", { class: "actions" }, actions) : null);
}

/** A form in a dialog. It stays open if saving fails, so nothing typed is lost. */
export function formDialog(title, fields, onSave, okLabel = "Save") {
  const form = h("form", { class: "dialog-form" }, h("h2", {}, title), fields,
    h("div", { class: "actions" },
      h("button", { class: "btn", type: "button", onclick: () => dialog.close() }, "Cancel"),
      h("button", { class: "btn primary", type: "submit" }, okLabel)));
  const dialog = h("dialog", { class: "dialog" }, form);
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    busy(form.querySelector("button[type=submit]"), async () => { await onSave(formData(form), form); dialog.close(); });
  });
  dialog.addEventListener("close", () => dialog.remove());
  document.body.append(dialog);
  dialog.showModal();
}

export const empty = (text, ...actions) => h("div", { class: "empty card" }, h("p", { class: "muted" }, text), actions);

export function confirmDialog(message, okLabel = "Yes") {
  return new Promise((resolve) => {
    const dialog = h("dialog", { class: "dialog" },
      h("p", {}, message),
      h("div", { class: "actions" },
        h("button", { class: "btn", onclick: () => { dialog.close(); resolve(false); } }, "Cancel"),
        h("button", { class: "btn primary", onclick: () => { dialog.close(); resolve(true); } }, okLabel)));
    dialog.addEventListener("close", () => { dialog.remove(); resolve(false); });
    document.body.append(dialog);
    dialog.showModal();
  });
}

// ------------------------------------------------------------ Ethiopian dates

export const MONTHS = ["Meskerem", "Tikimt", "Hidar", "Tahsas", "Tir", "Yekatit",
  "Megabit", "Miyazya", "Ginbot", "Sene", "Hamle", "Nehase", "Pagume"];

/** Day / month / year pickers that produce "YYYY-MM-DD" in the Ethiopian calendar. */
export function ecDateInput(name, value = "", { year } = {}) {
  const [y, m, d] = (value || "").split("-").map(Number);
  const hidden = h("input", { type: "hidden", name, value });
  const day = select("", [["", "Day"], ...Array.from({ length: 30 }, (_, i) => [i + 1, i + 1])], d || "", { "aria-label": "Day" });
  const month = select("", [["", "Month"], ...(language() === "am" ? MONTHS_AM : MONTHS).map((n, i) => [i + 1, n])], m || "", { "aria-label": "Month" });
  const yr = h("input", { type: "number", min: 1990, max: 2100, value: y || year || "", "aria-label": "Year (E.C.)", class: "year" });
  const sync = () => {
    hidden.value = day.value && month.value && yr.value
      ? `${yr.value}-${String(month.value).padStart(2, "0")}-${String(day.value).padStart(2, "0")}` : "";
  };
  [day, month, yr].forEach((el) => el.addEventListener("input", sync));
  sync();
  return h("span", { class: "ec-date" }, day, month, yr, hidden);
}

export const ecLabel = (d) => (d ? (language() === "am" ? d.label_am || d.label_en : d.label_en) : "");

export function when(ts) {
  return new Date(ts * 1000).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}
