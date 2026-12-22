// The left menu, grouped by task, with an icon for each screen so it is found by
// sight rather than by reading. Routes not listed here still show, under "More".

import { h } from "./ui.js";

// Groups in menu order; each lists its screens in the order a teacher reaches for them.
export const GROUPS = [
  { id: "home", label: "", paths: ["overview"] },
  { id: "teach", label: "Teaching", paths: ["learning", "questions", "plans", "coverage", "play", "contests", "league", "worksheets", "groups", "tutoring", "bank", "packs"] },
  { id: "students", label: "Students", paths: ["students", "attendance", "atrisk", "awards"] },
  { id: "results", label: "Results", paths: ["marks", "insights", "mastery", "readiness"] },
  { id: "admin", label: "School setup", paths: ["classes", "staff", "years", "school", "system", "data", "audit"] },
  { id: "more", label: "More", paths: [] },
];

export const groupOf = (path) => GROUPS.find((g) => g.paths.includes(path)) || GROUPS[GROUPS.length - 1];

// Simple line icons (24 × 24, drawn with the text colour).
const ICONS = {
  overview: "M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z",
  learning: "M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5zM4 20.5A2.5 2.5 0 0 0 6.5 23H20v-5M8 8h8M8 12h5",
  plans: "M9 3h6v3H9zM7 4.5H5V21h14V4.5h-2M8.5 11h7M8.5 15h7M8.5 19h4",
  play: "M12 3a9 9 0 1 1 0 18 9 9 0 0 1 0-18zM10 8.5v7l6-3.5z",
  contests: "M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0zM17 6h3v1.5A3.5 3.5 0 0 1 16.5 11M7 6H4v1.5A3.5 3.5 0 0 0 7.5 11",
  worksheets: "M7 9V3h10v6M7 17H4v-8h16v8h-3M7 14h10v7H7z",
  groups: "M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM2 21a7 7 0 0 1 14 0M16 3.3a4 4 0 0 1 0 7.4M18 14.2a7 7 0 0 1 4 6.8",
  tutoring: "M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM2 21a7 7 0 0 1 14 0M16 3.3a4 4 0 0 1 0 7.4M18 14.2a7 7 0 0 1 4 6.8",
  bank: "M12 3a9 9 0 1 1 0 18 9 9 0 0 1 0-18zM9.5 9.2a2.6 2.6 0 1 1 3.6 2.4c-.7.3-1.1 1-1.1 1.7v.4M12 17v.01",
  students: "M12 12a4.5 4.5 0 1 0 0-9 4.5 4.5 0 0 0 0 9zM3.5 21a8.5 8.5 0 0 1 17 0",
  attendance: "M4 5h16v16H4zM4 10h16M8 3v4M16 3v4M9 15.5l2 2 4-4",
  atrisk: "M12 3.5 22 20.5H2zM12 10v4.5M12 17.5v.01",
  awards: "M12 15a6 6 0 1 0 0-12 6 6 0 0 0 0 12zM8.6 14 7 22l5-3 5 3-1.6-8",
  marks: "M4 20h4L19 9l-4-4L4 16zM13.5 6.5l4 4",
  insights: "M4 20V11M10 20V4M16 20v-6M2 20h20",
  mastery: "M4 4h6.5v6.5H4zM13.5 4H20v6.5h-6.5zM4 13.5h6.5V20H4zM13.5 13.5H20V20h-6.5z",
  readiness: "M12 3l2.6 5.6 6.1.7-4.5 4.2 1.2 6L12 16.6 6.6 19.5l1.2-6L3.3 9.3l6.1-.7z",
  coverage: "M4 5h10M4 12h10M4 19h6M17 5l1.5 1.5L21.5 3.5M17 12l1.5 1.5 3-3",
  questions: "M4 4h16v12H9l-5 4zM9.5 8.5a2.5 2.5 0 1 1 3.4 2.3c-.6.3-.9.7-.9 1.2M12 13.6v.01",
  league: "M12 3v3M12 18v3M3 12h3M18 12h3M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z",
  packs: "M4 8l8-4 8 4v9l-8 4-8-4zM4 8l8 4 8-4M12 12v9",
  classes: "M3 21h18M5 21V8l7-5 7 5v13M9.5 21v-5h5v5M10 10h4",
  staff: "M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM2 21a7 7 0 0 1 14 0M19 8v6M16 11h6",
  years: "M4 5h16v16H4zM4 10h16M8 3v4M16 3v4M8 14h3M8 17.5h6",
  school: "M4 7h9M17 7h3M15 5v4M4 12h3M11 12h9M9 10v4M4 17h11M19 17h1M17 15v4",
  system: "M4 4h16v6H4zM4 14h16v6H4zM8 7h.01M8 17h.01",
  data: "M12 3v12M7 10l5 5 5-5M4 21h16",
  audit: "M9 6h11M9 12h11M9 18h11M4.5 6h.01M4.5 12h.01M4.5 18h.01",
  menu: "M4 6h16M4 12h16M4 18h16",
  close: "M6 6l12 12M18 6 6 18",
  more: "M5 12h.01M12 12h.01M19 12h.01",
};

const SVG = "http://www.w3.org/2000/svg";
export function icon(name, cls = "nav-ico") {
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("class", cls);
  const path = document.createElementNS(SVG, "path");
  path.setAttribute("d", ICONS[name] || ICONS.more);
  svg.append(path);
  return svg;
}

/** The grouped menu for ``routes`` (already filtered to what this person may see). */
export function navGroups(routes, current) {
  const by = (g) => {
    const mine = routes.filter((r) => groupOf(r.path) === g);
    return mine.sort((a, b) => rank(g, a.path) - rank(g, b.path));
  };
  return GROUPS.map((g) => {
    const items = by(g);
    if (!items.length) return null;
    return h("div", { class: "nav-group" },
      g.label ? h("p", { class: "nav-heading" }, g.label) : null,
      items.map((r) => h("a", { href: `#/${r.path}`, class: r.path === current ? "active" : "", "aria-current": r.path === current ? "page" : null },
        icon(r.path), h("span", {}, r.label))));
  });
}

const rank = (g, path) => {
  const i = g.paths.indexOf(path);
  return i < 0 ? 999 : i;
};

/** "Teaching › Contests" above a page: where you are, and a way back to the list. */
export function crumbs(menuRoute, linkBack) {
  if (!menuRoute || menuRoute.path === "overview") return null;
  const g = groupOf(menuRoute.path);
  return h("nav", { class: "crumbs no-print", "aria-label": "You are here" },
    g.label ? h("span", {}, g.label) : null,
    g.label ? h("span", { class: "sep", "aria-hidden": "true" }, "›") : null,
    linkBack ? h("a", { href: `#/${menuRoute.path}` }, menuRoute.label) : h("span", {}, menuRoute.label));
}
