// A show/hide button for every password field, on the student page and the staff pages,
// including fields added later (dialogs, sign-in forms). The password is hidden again
// when its form is sent, so the browser never stores it as plain text.
(() => {
  const EYE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>';
  const EYE_OFF = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 3l18 18M10.6 5.1A10.7 10.7 0 0 1 12 5c6.4 0 10 7 10 7a17.6 17.6 0 0 1-3.2 4.1M6.6 6.6A17.4 17.4 0 0 0 2 12s3.6 7 10 7a10 10 0 0 0 5.4-1.6M9.9 9.9a3 3 0 0 0 4.2 4.2"/></svg>';
  const amharic = () => {
    try { return (document.documentElement.lang || localStorage.getItem("lang")) === "am"; } catch { return false; }
  };
  const words = (shown) => (amharic() ? (shown ? "የይለፍ ቃሉን ደብቅ" : "የይለፍ ቃሉን አሳይ") : (shown ? "Hide password" : "Show password"));

  function enhance(input) {
    if (input.dataset.pwToggle) return;
    input.dataset.pwToggle = "1";
    const wrap = document.createElement("span");
    wrap.className = "pw-wrap";
    input.parentNode.insertBefore(wrap, input);
    wrap.append(input);
    const button = document.createElement("button");
    button.type = "button";
    button.className = "pw-toggle";
    const sync = () => {
      const shown = input.type === "text";
      button.innerHTML = shown ? EYE_OFF : EYE;
      button.setAttribute("aria-pressed", String(shown));
      button.setAttribute("aria-label", words(shown));
      button.title = words(shown);
    };
    button.addEventListener("click", () => {
      input.type = input.type === "password" ? "text" : "password";
      sync();
      input.focus();
    });
    input.form?.addEventListener("submit", () => { input.type = "password"; sync(); }, true);
    wrap.append(button);
    sync();
  }

  const scan = (root) => root.querySelectorAll?.('input[type="password"]').forEach(enhance);
  new MutationObserver((changes) => changes.forEach((c) => c.addedNodes.forEach((node) => {
    if (node.nodeType !== 1) return;
    if (node.matches('input[type="password"]')) enhance(node);
    else scan(node);
  }))).observe(document.documentElement, { childList: true, subtree: true });
  scan(document);
})();
