// 1-to-5 peer groups: a leader and up to five classmates who study together.
// Made from the mastery grid with one press (the strongest lead, every group is mixed);
// the teacher can then move students and change leaders, and print the list for the wall.

import { api } from "../api.js";
import { busy, confirmDialog, empty, h, pageHead, select } from "../ui.js";
import { classTabs, myClasses, pickClass } from "./shared.js";

export async function renderGroups(classId) {
  const classes = await myClasses({ groups: true });
  if (!classes.length) return h("div", {}, pageHead("1-to-5 groups"), empty("There are no classes for you yet."));
  const section = pickClass(classes, classId);
  const root = h("div", {});
  let data = await api(`/school/classes/${section.id}/peer-groups`);

  const make = (button) => busy(button, async () => {
    if (data.groups.length && !await confirmDialog("Make new groups for the whole class? The groups you have now are replaced.", "Make new groups")) return;
    data = await api(`/school/classes/${section.id}/peer-groups`, { method: "POST", body: { size: Number(sizeSel.value) } });
    draw();
  });
  const sizeSel = select("size", [[6, "1 leader + 5"], [5, "1 leader + 4"], [4, "1 leader + 3"]], 6);

  const draw = () => {
    const head = pageHead("1-to-5 groups", `${section.label} · ${data.groups.length} groups`,
      h("a", { class: "btn no-print", href: `#/mastery/${section.id}` }, "Mastery grid"),
      data.groups.length ? h("button", { class: "btn no-print", onclick: () => window.print() }, "Print") : null);
    const maker = h("section", { class: "card no-print groups-maker" },
      h("div", {}, h("strong", {}, data.groups.length ? "Make the groups again" : "Make groups from the mastery grid"),
        h("p", { class: "muted small" }, "The students who know the most become leaders, one per group. The others are shared out so every group has a mix of strong and weaker students.")),
      h("div", { class: "row wrap" }, sizeSel,
        h("button", { class: `btn ${data.groups.length ? "" : "primary"}`, onclick: (e) => make(e.currentTarget) },
          data.groups.length ? "Make new groups" : "Make groups")));
    if (!data.groups.length) {
      root.replaceChildren(head, classTabs(classes, section.id, "groups"), maker,
        h("section", { class: "card muted small" }, h("h2", {}, "How 1-to-5 groups help"),
          h("ul", {},
            h("li", {}, "Each leader helps up to five classmates, in class and after school."),
            h("li", {}, "Students see their group on their page. Leaders also see which units each member is struggling with."),
            h("li", {}, "Make the groups again after a few weeks: as students improve, the groups change."))));
      return;
    }
    const move = (studentId, groupId) => busy(null, async () => {
      data = await api(`/school/classes/${section.id}/peer-groups/move`, { method: "POST", body: { student_id: studentId, group_id: groupId } });
      draw();
    });
    const lead = (groupId, studentId) => busy(null, async () => {
      data = await api(`/school/classes/${section.id}/peer-groups/${groupId}/leader`, { method: "PUT", body: { student_id: studentId } });
      draw();
    });
    const mover = (m, current) => {
      const sel = h("select", { class: "no-print groups-move", "aria-label": `Move ${m.full_name}`,
        onchange: () => move(m.id, sel.value) },
        current ? null : h("option", { value: "" }, "Put in a group…"),
        data.groups.map((g) => h("option", { value: g.id, selected: g.id === current }, `Group ${g.number}`)));
      return sel;
    };
    const units = (m) => m.struggling?.length
      ? h("span", { class: "groups-units" }, m.struggling.map((u) => h("span", { class: "chip bad", title: u.title }, `U${u.number}`)))
      : null;
    const cards = data.groups.map((g) => h("section", { class: "card group-box" },
      h("h2", {}, `Group ${g.number}`),
      g.leader ? h("div", { class: "groups-leader" },
        h("span", { class: "groups-star", "aria-hidden": "true" }, "★"),
        h("div", {}, h("strong", {}, g.leader.full_name), h("small", { class: "muted groups-sub" }, `Leader · ${g.leader.mastered} ${g.leader.mastered === 1 ? "unit" : "units"} mastered`)),
        mover(g.leader, g.id)) : h("p", { class: "muted small" }, "No leader: make one of the members leader."),
      h("ul", { class: "groups-members" }, g.members.map((m) => h("li", {},
        h("span", { class: "grow" }, m.full_name, " ", units(m)),
        h("span", { class: "groups-actions no-print" },
          h("button", { class: "link", onclick: () => lead(g.id, m.id) }, "Make leader"),
          mover(m, g.id)))))));
    root.replaceChildren(...[head, classTabs(classes, section.id, "groups"),
      data.unplaced.length ? h("section", { class: "card notice" }, h("h2", {}, "Not in a group yet"),
        h("p", { class: "muted small" }, "New to the class since the groups were made."),
        h("ul", { class: "groups-members" }, data.unplaced.map((m) => h("li", {}, h("span", { class: "grow" }, m.full_name), mover(m, null))))) : null,
      h("div", { class: "groups-grid" }, cards),
      h("p", { class: "muted small no-print" }, "Red unit chips: units the student is struggling with, from the mastery grid."),
      maker].filter(Boolean));
  };
  draw();
  return root;
}
