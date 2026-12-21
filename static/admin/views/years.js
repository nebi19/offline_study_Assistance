import { api } from "../api.js";
import { busy, ecDateInput, ecLabel, field, formData, h, input, pageHead, toast } from "../ui.js";

export async function renderYears() {
  const { years } = await api("/school/years");
  const box = h("div", {});
  const refresh = async () => box.replaceWith(await renderYears());
  const next = years.length ? Math.max(...years.map((y) => y.ec_year)) + 1 : guessYear();

  const form = h("form", { class: "card", onsubmit: (e) => {
    e.preventDefault();
    const d = formData(form);
    if (!d.starts_on || !d.ends_on) { toast("Choose the first and last day of the year", "bad"); return; }
    busy(form.querySelector("button"), async () => {
      await api("/school/years", { method: "POST", body: { ec_year: Number(d.ec_year), starts_on: d.starts_on, ends_on: d.ends_on, make_current: d.make_current } });
      toast("Academic year created");
      await refresh();
    });
  } },
  h("h2", {}, "New academic year"),
  h("p", { class: "muted" }, "Dates are in the Ethiopian calendar. The year is split into two semesters; you can lock terms later."),
  h("div", { class: "grid3" },
    field("Year (E.C.)", input("ec_year", { type: "number", min: 1990, max: 2100, value: next, required: true })),
    field("First day", ecDateInput("starts_on", `${next}-01-01`)),
    field("Last day", ecDateInput("ends_on", `${next}-10-30`))),
  h("label", { class: "check" }, h("input", { type: "checkbox", name: "make_current", checked: !years.length }), h("span", {}, "Make it the current year")),
  h("div", { class: "actions" }, h("button", { class: "btn primary", type: "submit" }, "Create year")));

  const list = years.map((y) => h("article", { class: "card year" },
    h("div", { class: "row" },
      h("h2", {}, y.label),
      y.is_current ? h("span", { class: "chip good" }, "Current")
        : h("button", { class: "btn", onclick: (e) => busy(e.target, async () => {
            await api(`/school/years/${y.id}/current`, { method: "POST" });
            toast(`${y.label} is now the current year`);
            await refresh();
          }) }, "Make current")),
    h("p", { class: "muted" }, `${ecLabel(y.starts_on)} – ${ecLabel(y.ends_on)}`),
    h("ul", { class: "terms" }, y.terms.map((t) => h("li", {},
      h("strong", {}, t.name), ` ${ecLabel(t.starts_on)} – ${ecLabel(t.ends_on)}`,
      t.locked ? h("span", { class: "chip" }, "Locked") : null)))));

  box.append(pageHead("Academic years", "Classes and students belong to a year. Only one year is current."), ...list, form);
  return box;
}

function guessYear() {
  // Ethiopian year starts in September; it is 7 years behind (8 from Meskerem to Tahsas).
  const now = new Date();
  return now.getFullYear() - (now.getMonth() >= 8 ? 7 : 8);
}
