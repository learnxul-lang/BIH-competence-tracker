"use strict";
(() => {
  const root = document.querySelector("[data-classroom]");
  if (!root) return;
  const focus = root.querySelector("[data-classroom-focus]");
  if (focus) {
    focus.hidden = false;
    focus.addEventListener("click", () => {
      const active = root.classList.toggle("classroom-focused");
      focus.setAttribute("aria-pressed", String(active));
      focus.textContent = active ? "Exit focus mode" : "Focus mode";
    });
  }
  const split = root.querySelector("[data-fv-split]");
  if (split) split.addEventListener("click", () => {
    const reference = root.querySelector("[data-fv-reference]");
    split.setAttribute("aria-expanded", String(!reference.hidden));
  });
  const note = root.querySelector("[data-classroom-note]");
  const reading = root.querySelector("[data-classroom-reading]");
  if (note && reading) {
    const bar = reading.querySelector("[data-classroom-reading-progress]");
    const label = reading.querySelector("[data-classroom-reading-label]");
    reading.hidden = false;
    let pending = false;
    const measure = () => {
      pending = false;
      const rect = note.getBoundingClientRect();
      const value = Math.round(100 * Math.max(0, Math.min(1, (window.innerHeight - rect.top) / Math.max(1, rect.height))));
      bar.value = value;
      label.textContent = value + "%";
    };
    const schedule = () => { if (!pending) { pending = true; requestAnimationFrame(measure); } };
    window.addEventListener("scroll", schedule, {passive: true});
    window.addEventListener("resize", schedule);
    if (typeof ResizeObserver !== "undefined") new ResizeObserver(schedule).observe(note);
    measure();
  }

  const form = root.querySelector("[data-classroom-practice]");
  if (!form) return;
  const questions = Array.from(form.querySelectorAll("[data-practice-question]"));
  const progress = form.querySelector("[data-practice-progress]");
  const position = form.querySelector("[data-practice-position]");
  const count = form.querySelector("[data-practice-count]");
  const bar = form.querySelector("[data-practice-bar]");
  const review = form.querySelector("[data-practice-review]");
  const list = form.querySelector("[data-practice-review-list]");
  const error = form.querySelector("[data-practice-error]");
  const back = form.querySelector("[data-practice-back]");
  const next = form.querySelector("[data-practice-next]");
  const submit = form.querySelector("[data-practice-submit]");
  if (!questions.length || ![progress,position,count,bar,review,list,error,back,next,submit].every(Boolean)) return;
  const draftKey = form.dataset.draftKey;
  const readDraft = () => {
    if (!draftKey) return;
    try {
      const data = JSON.parse(sessionStorage.getItem(draftKey) || "{}");
      for (const question of questions) for (const field of question.querySelectorAll("input")) {
        if (typeof data[field.name] !== "string") continue;
        if (field.type === "radio") field.checked = field.value === data[field.name];
        else field.value = data[field.name].slice(0, 1500);
      }
      // Remove older attempt drafts for this same account/course/unit.
      const prefix = draftKey.slice(0, draftKey.lastIndexOf(":")+1);
      for (let i=sessionStorage.length-1;i>=0;i--) {
        const key=sessionStorage.key(i);
        if (key && key.startsWith(prefix) && key!==draftKey) sessionStorage.removeItem(key);
      }
    } catch (_) { /* Private browsing/storage unavailable: native form remains usable. */ }
  };
  const saveDraft = () => {
    if (!draftKey) return;
    try {
      const data = {};
      for (const question of questions) {
        const field = question.querySelector("input");
        if (field) data[field.name] = response(question);
      }
      sessionStorage.setItem(draftKey, JSON.stringify(data));
    } catch (_) {}
  };
  readDraft();
  let index = 0;
  let reviewing = false;
  let sending = false;

  function response(question) {
    const radio = question.querySelector('input[type="radio"]');
    const field = radio ? question.querySelector('input[type="radio"]:checked') : question.querySelector("input");
    return field ? field.value : "";
  }
  function valid(question) {
    return Boolean(response(question).trim()) &&
      Array.from(question.querySelectorAll("input")).every(field => field.validity.valid);
  }
  function animate(element, className) {
    if (!element) return;
    element.classList.remove(className);
    // Restart only on a deliberate selection, first entry or stage change.
    void element.offsetWidth;
    element.classList.add(className);
  }
  function syncAnswer(question, celebrate = false) {
    const answered = valid(question);
    const wasAnswered = question.classList.contains("has-answer");
    question.classList.toggle("has-answer", answered);
    question.querySelectorAll(".fv-choice").forEach(choice => {
      const radio = choice.querySelector('input[type="radio"]');
      choice.classList.toggle("is-selected", Boolean(radio && radio.checked));
    });
    const status = question.querySelector("[data-practice-entry-status]");
    if (status) {
      status.hidden = !answered;
      if (answered && !wasAnswered && celebrate) animate(status, "practice-entry-pop");
    }
    // These styles acknowledge entry only; correctness remains server-side.
  }
  function updateCount() {
    const answered = questions.filter(valid).length;
    count.textContent = answered + " of " + questions.length + " answered";
  }
  function clearError() {
    error.hidden = true;
    error.textContent = "";
  }
  function showQuestion(i, moveFocus = true) {
    index = i;
    reviewing = false;
    clearError();
    review.hidden = true;
    questions.forEach((question, n) => { question.hidden = n !== i; syncAnswer(question); });
    if (moveFocus) animate(questions[i], "practice-enter");
    position.textContent = "Question " + (i + 1) + " of " + questions.length;
    bar.value = i + 1;
    back.hidden = i === 0;
    next.hidden = false;
    next.textContent = i === questions.length - 1 ? "Review answers" : "Next question →";
    submit.hidden = true;
    updateCount();
    if (moveFocus) questions[i].querySelector("legend").focus();
  }
  function showError(i) {
    showQuestion(i, false);
    error.textContent = "Answer this question before continuing.";
    error.hidden = false;
    const field = questions[i].querySelector("input");
    if (field) field.focus();
  }
  function showReview() {
    const missing = questions.findIndex(question => !valid(question));
    if (missing !== -1) { showError(missing); return; }
    reviewing = true;
    clearError();
    questions.forEach(question => { question.hidden = true; });
    list.replaceChildren();
    questions.forEach((question, i) => {
      const item = document.createElement("li");
      const prompt = document.createElement("strong");
      prompt.textContent = question.querySelector("legend").textContent;
      const answer = document.createElement("p");
      answer.textContent = response(question);
      const edit = document.createElement("button");
      edit.type = "button";
      edit.textContent = "Edit answer " + (i + 1);
      edit.addEventListener("click", () => showQuestion(i));
      item.append(prompt, answer, edit);
      list.append(item);
    });
    review.hidden = false;
    animate(review, "practice-enter");
    position.textContent = "Final answer review";
    bar.value = questions.length;
    back.hidden = false;
    next.hidden = true;
    submit.hidden = false;
    updateCount();
    review.querySelector("h4").focus();
  }
  function advance() {
    if (!valid(questions[index])) { showError(index); return; }
    if (index === questions.length - 1) showReview();
    else showQuestion(index + 1);
  }
  back.addEventListener("click", () => showQuestion(reviewing ? questions.length - 1 : Math.max(0, index - 1)));
  next.addEventListener("click", advance);
  function onAnswer(event) {
    const question = event.target.closest("[data-practice-question]");
    if (!question || !(event.target instanceof HTMLInputElement)) return;
    clearError();
    syncAnswer(question, true);
    updateCount();
    saveDraft();
  }
  form.addEventListener("input", onAnswer);
  form.addEventListener("change", onAnswer);
  const feedback = root.querySelector("[data-practice-feedback]");
  if (feedback) feedback.addEventListener("toggle", () => {
    if (feedback.open) animate(feedback.querySelector(".practice-feedback-body"), "practice-enter");
  });
  form.addEventListener("submit", event => {
    if (sending) { event.preventDefault(); return; }
    if (!reviewing) { event.preventDefault(); advance(); return; }
    const missing = questions.findIndex(question => !valid(question));
    if (missing !== -1) { event.preventDefault(); showError(missing); return; }
    sending = true;
    submit.disabled = true;
    submit.textContent = "Checking practice…";
  });
  window.addEventListener("pageshow", () => {
    sending = false;
    submit.disabled = false;
    submit.textContent = "Check practice";
  });
  // Keep the native inputs enabled and in the same CSRF-protected form.
  // No answer keys or marking logic in the client, no persistent storage.
  // Without JavaScript the complete question form is usable.
  form.noValidate = true;
  progress.hidden = false;
  showQuestion(Math.max(0, questions.findIndex(question => !valid(question))), false);
})();
