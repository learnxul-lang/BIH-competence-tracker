"use strict";
(() => {
  const lab = document.querySelector("[data-laboratory]");
  const form = lab?.querySelector("[data-lab-form]");
  if (!form) return;
  const tabs = lab.querySelector("[data-lab-tabs]");
  const buttons = [...tabs.querySelectorAll("[data-lab-tab]")];
  const panels = [...form.querySelectorAll("[data-lab-panel]")];
  const editor = form.querySelector("#foundation-code");
  const evidence = form.querySelector("#foundation-evidence");
  const report = form.querySelector("[data-practice-report]");
  const review = form.querySelector("[data-lab-review]");
  const reviewButton = form.querySelector("[data-lab-review-button]");
  const submit = form.querySelector("[data-lab-submit]");
  const confirm = form.querySelector("[data-lab-confirm]");
  const error = form.querySelector("[data-lab-error]");
  const lines = form.querySelector("[data-lab-lines]");
  const sizing = form.querySelector("[data-lab-sizing]");
  const mobile = matchMedia("(max-width: 1100px)");
  let active = "task";
  let reviewed = null;
  const snapshot = () => JSON.stringify([editor.value, evidence.value, report.value]);
  function select(name, focus = false) {
    active = name;
    for (const button of buttons) {
      if (button.dataset.labTab === name) button.setAttribute("aria-current", "true");
      else button.removeAttribute("aria-current");
    }
    for (const panel of panels) {
      const kind = panel.dataset.labPanel;
      panel.hidden = mobile.matches && kind !== name && !(kind === "runtime" && (name === "editor" || name === "tests"));
    }
    for (const link of form.querySelectorAll("[data-lab-go]")) link.hidden = !mobile.matches || (link.dataset.labGo === "editor" ? name !== "task" : name !== "editor");
    if (focus) {
      const target = buttons.find(button => button.dataset.labTab === name);
      target?.focus();
    }
  }
  tabs.hidden = false;
  buttons.forEach(button => button.addEventListener("click", () => select(button.dataset.labTab)));
  form.querySelectorAll("[data-lab-go]").forEach(button => button.addEventListener("click", () => { select(button.dataset.labGo, true); const target = form.querySelector("[data-lab-panel='" + button.dataset.labGo + "']"); target?.scrollIntoView({block:"start"}); }));
  mobile.addEventListener("change", () => select(active));
  // A request for terminal input must reveal the running console, even if the learner switched panels.
  const terminalInput = form.querySelector("[data-python-input-row]");
  if (terminalInput && typeof MutationObserver !== "undefined") {
    new MutationObserver(() => {
      if (!terminalInput.hidden && mobile.matches && !["editor","tests"].includes(active)) {
        select("editor");
        terminalInput.querySelector("input")?.focus();
      }
    }).observe(terminalInput, {attributes: true, attributeFilter: ["hidden"]});
  }
  select(active);
  if (sizing) {
    sizing.hidden = false;
    const smaller = sizing.querySelector("[data-lab-smaller]");
    const larger = sizing.querySelector("[data-lab-larger]");
    const resize = delta => {
      editor.rows = Math.max(8, Math.min(32, editor.rows + delta));
      smaller.disabled = editor.rows <= 8;
      larger.disabled = editor.rows >= 32;
      syncLines();
    };
    smaller.addEventListener("click", () => resize(-4));
    larger.addEventListener("click", () => resize(4));
  }
  function syncLines() {
    if (!lines) return;
    const count = editor.value.split("\n").length;
    lines.textContent = Array.from({length: count}, (_, i) => i + 1).join("\n");
    lines.scrollTop = editor.scrollTop;
  }
  if (lines) {
    lines.hidden = false;
    editor.addEventListener("input", syncLines);
    editor.addEventListener("scroll", () => { lines.scrollTop = editor.scrollTop; });
    syncLines();
  }
  function invalidateReview() {
    reviewed = null;
    review.hidden = true;
    confirm.checked = false;
    submit.hidden = true;
    submit.disabled = true;
    reviewButton.hidden = false;
    error.hidden = true;
  }
  function notify(message) {
    error.textContent = message;
    error.hidden = false;
  }
  function showReview() {
    select("evidence");
    if (!evidence.checkValidity()) { evidence.reportValidity(); return; }
    if (!editor.value.trim() && !evidence.value.trim()) {
      notify("Write a solution or provide GitHub evidence before submitting.");
      return;
    }
    review.querySelector("[data-lab-preview-answer]").textContent = editor.value || "No written solution";
    review.querySelector("[data-lab-preview-evidence]").textContent = evidence.value || "No repository evidence";
    review.querySelector("[data-lab-preview-report]").textContent = report.value || "No advisory report recorded";
    reviewed = snapshot();
    confirm.checked = false;
    review.hidden = false;
    error.hidden = true;
    reviewButton.hidden = true;
    submit.hidden = false;
    submit.disabled = true;
    review.querySelector("h4").focus();
  }
  reviewButton.addEventListener("click", showReview);
  review.querySelector("[data-lab-edit]").addEventListener("click", () => {
    invalidateReview();
    select("editor");
    editor.focus();
  });
  confirm.addEventListener("change", () => { submit.disabled = !confirm.checked || reviewed !== snapshot(); });
  [editor,evidence,report].forEach(field => field.addEventListener("input", invalidateReview));
  form.addEventListener("invalid", event => {
    if (event.target === evidence) select("evidence");
    if (event.target === editor) select("editor");
  }, true);
  // Guard the actual form submit in capture phase, before the existing autosave listener.
  // Only the original POST action submits; the server remains authoritative.
  form.addEventListener("submit", event => {
    if (["draft", "upgrade_lab"].includes(event.submitter?.value)) return;
    if (event.submitter !== submit || !confirm.checked || reviewed !== snapshot()) {
      event.preventDefault();
      event.stopImmediatePropagation();
      showReview();
      return;
    }
  }, true);
  invalidateReview();
  window.addEventListener("pageshow", () => {
    syncLines();
    invalidateReview();
    select(active);
  });
})();
