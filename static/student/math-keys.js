// Keys for signs a phone or school keyboard does not have, under the box for a typed answer.
// Plain script, loaded before app.js: it uses app.js's helpers (el, t) when called.

// What a key shows, what it puts before and after the cursor, and its name for screen readers.
const MATH_KEYS = [
  ["a⁄b", "/", "", "keyFraction"], ["√", "√", "", "keyRoot"], ["∛", "∛", "", "keyCubeRoot"], ["x²", "²", "", "keySquare"], ["x³", "³", "", "keyCube"],
  ["xⁿ", "^", "", "keyPower"], ["×", "×", "", "keyTimes"], ["÷", "÷", "", "keyDivide"], ["−", "−", "", "keyMinus"], ["( )", "(", ")", "keyBrackets"],
  ["π", "π", "", "keyPi"], ["°", "°", "", "keyDegree"], ["≤", "≤", "", "keyLessEqual"], ["≥", "≥", "", "keyMoreEqual"],
];
const SET_KEYS = [
  ["{ }", "{", "}", "keyBraces"], ["∅", "∅", "", "keyEmpty"], ["∈", "∈", "", "keyIn"], ["∉", "∉", "", "keyNotIn"],
  ["⊆", "⊆", "", "keySubset"], ["∪", "∪", "", "keyUnion"], ["∩", "∩", "", "keyMeet"],
];

/** The keys for one answer box; those for sets come first when the question is about sets. */
function mathKeys(input, question = "") {
  const sets = /[{}∈∉⊂⊆∪∩∅]|\bsets?\b|\bsubsets?\b/i.test(question);
  const put = (before, after) => {
    const from = input.selectionStart ?? input.value.length, to = input.selectionEnd ?? from;
    const chosen = input.value.slice(from, to);
    if (input.value.length - chosen.length + before.length + chosen.length + after.length > input.maxLength) return;
    input.setRangeText(before + chosen + after, from, to, "end");
    const at = from + before.length + chosen.length;
    input.focus();
    input.setSelectionRange(at, at);
    input.dispatchEvent(new Event("input", { bubbles: true }));
  };
  return el("div", { class: "math-keys", role: "group", "aria-label": t("keys") },
    (sets ? [...SET_KEYS, ...MATH_KEYS] : MATH_KEYS).map(([shown, before, after, name]) =>
      el("button", { type: "button", title: t(name), "aria-label": t(name),
        onmousedown: (e) => e.preventDefault(),                 // the cursor stays in the box
        onclick: () => put(before, after) }, shown)));
}
