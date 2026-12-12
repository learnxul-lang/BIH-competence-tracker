/* Enhance the native registration form without storing personal data or passwords. */
(() => {
  "use strict";
  const form = document.getElementById("bih-registration-form");
  if (!form) return;
  const stages = Array.from(form.querySelectorAll("[data-step]"));
  const progress = document.getElementById("reg-progress");
  const bar = document.getElementById("reg-progress-bar");
  const count = document.getElementById("reg-step-count");
  const labels = Array.from(progress.querySelectorAll("li"));
  const back = document.getElementById("reg-back");
  const next = document.getElementById("reg-next");
  const submit = document.getElementById("reg-submit");
  const submitLabel = document.getElementById("reg-submit-label");
  const status = document.getElementById("reg-submit-status");
  const spinner = submit.querySelector(".bih-reg-spinner");
  const first = form.elements.namedItem("password1");
  const second = form.elements.namedItem("password2");
  const passwordFeedback = document.getElementById("reg-password-feedback");
  if (stages.length !== 4 || !first || !second) return;
  let current = 0;
  let submitting = false;

  function showStep(index, focus = true) {
    current = index;
    stages.forEach((stage, i) => { stage.hidden = i !== index; });
    labels.forEach((label, i) => {
      if (i === index) label.setAttribute("aria-current", "step");
      else label.removeAttribute("aria-current");
    });
    bar.value = index + 1;
    count.textContent = "Step " + (index + 1) + " of " + stages.length;
    back.hidden = index === 0;
    next.hidden = index === stages.length - 1;
    submit.hidden = index !== stages.length - 1;
    if (focus) stages[index].querySelector("h2").focus();
  }

  function customRules(field) {
    field.setCustomValidity("");
    const value = field.value.trim();
    if (field.name === "cellphone" && value) {
      const digits = value.replace(/\D/g, "").length;
      if (!/^\+?[0-9][0-9 ()-]{6,28}$/.test(value) || digits < 7 || digits > 15) {
        field.setCustomValidity("Enter a valid phone number.");
      }
    }
    if (field.name === "github_url" && value) {
      let valid = false;
      try {
        const url = new URL(value);
        valid = url.protocol === "https:" && url.host.toLowerCase() === "github.com" &&
          !url.username && !url.password && !url.search && !url.hash &&
          url.pathname.replace(/^\/+|\/+$/g, "").split("/").length === 1 &&
          !!url.pathname.replace(/^\/+|\/+$/g, "");
      } catch (_) { /* Invalid URL; show the field guidance. */ }
      if (!valid) field.setCustomValidity("Enter an HTTPS GitHub profile URL, not a repository URL.");
    }
    if (field.name === "full_name" && field.value && !value) {
      field.setCustomValidity("Enter your full name.");
    }
    if (field === first && first.value && first.minLength > 0 && first.value.length < first.minLength) {
      first.setCustomValidity("Use at least " + first.minLength + " characters.");
    }
    if (field === second && second.value && second.value !== first.value) {
      second.setCustomValidity("Passwords do not match.");
    }
  }

  function fieldFeedback(field) {
    customRules(field);
    const wrapper = field.closest(".bih-reg-field");
    if (!wrapper) return field.validity.valid;
    const feedback = wrapper.querySelector("[data-field-feedback]");
    const invalid = !field.validity.valid;
    field.classList.toggle("bih-invalid", invalid);
    if (invalid) field.setAttribute("aria-invalid", "true");
    else field.removeAttribute("aria-invalid");
    if (feedback) {
      feedback.id = field.id + "_client_error";
      feedback.textContent = invalid ? field.validationMessage : "";
      feedback.hidden = !invalid;
      const ids = (field.getAttribute("aria-describedby") || "").split(/\s+/).filter(Boolean)
        .filter(id => id !== feedback.id);
      if (invalid) ids.push(feedback.id);
      if (ids.length) field.setAttribute("aria-describedby", ids.join(" "));
      else field.removeAttribute("aria-describedby");
    }
    return !invalid;
  }

  function choiceFeedback(group) {
    const radios = Array.from(group.querySelectorAll('input[type="radio"]'));
    const valid = radios.some(radio => radio.checked);
    const message = group.querySelector("[data-choice-feedback]");
    if (message) {
      message.id = radios[0].name + "_client_error";
      message.hidden = valid;
      const ids = (group.getAttribute("aria-describedby") || "").split(/\s+/).filter(Boolean)
        .filter(id => id !== message.id);
      if (!valid) ids.push(message.id);
      if (ids.length) group.setAttribute("aria-describedby", ids.join(" "));
      else group.removeAttribute("aria-describedby");
    }
    group.classList.toggle("bih-invalid-group", !valid);
    return valid ? null : radios[0];
  }

  function validateStage(index) {
    const stage = stages[index];
    let invalid = null;
    stage.querySelectorAll("fieldset").forEach(group => {
      const field = choiceFeedback(group);
      if (!invalid && field) invalid = field;
    });
    stage.querySelectorAll(".bih-reg-field input").forEach(field => {
      if (!fieldFeedback(field) && !invalid) invalid = field;
    });
    return invalid;
  }

  function refreshPasswordFeedback() {
    const parts = [];
    if (first.value && first.minLength > 0) {
      parts.push(first.value.length >= first.minLength
        ? "Minimum length met." : "Use at least " + first.minLength + " characters.");
    }
    if (second.value) parts.push(first.value === second.value ? "Passwords match." : "Passwords do not match.");
    if (first.value) parts.push("Other password checks are completed by the server.");
    const message = parts.join(" ");
    if (passwordFeedback.textContent !== message) passwordFeedback.textContent = message;
    passwordFeedback.hidden = !message;
  }

  const toggles = Array.from(form.querySelectorAll("[data-password-toggle]"));
  function concealPasswords() {
    toggles.forEach(toggle => {
      const field = document.getElementById(toggle.getAttribute("aria-controls"));
      field.type = "password";
      toggle.setAttribute("aria-pressed", "false");
      toggle.textContent = "Show";
    });
  }

  toggles.forEach(toggle => {
    const field = document.getElementById(toggle.getAttribute("aria-controls"));
    toggle.hidden = false;
    field.parentElement.classList.add("bih-reg-password-enhanced");
    toggle.addEventListener("click", () => {
      const reveal = field.type === "password";
      field.type = reveal ? "text" : "password";
      toggle.setAttribute("aria-pressed", String(reveal));
      toggle.textContent = reveal ? "Hide" : "Show";
    });
  });

  form.querySelectorAll(".bih-reg-field input").forEach(field => {
    let touched = false;
    field.addEventListener("blur", () => { touched = true; fieldFeedback(field); });
    field.addEventListener("input", () => {
      if (touched || field.classList.contains("bih-invalid")) fieldFeedback(field);
      if (field === first || field === second) {
        if (second.value) fieldFeedback(second);
        refreshPasswordFeedback();
      }
    });
  });
  form.querySelectorAll('input[type="radio"]').forEach(radio => {
    radio.addEventListener("change", () => choiceFeedback(radio.closest("fieldset")));
  });

  function advance() {
    const invalid = validateStage(current);
    if (invalid) { invalid.focus(); return; }
    if (current < stages.length - 1) showStep(current + 1);
  }
  next.addEventListener("click", advance);
  back.addEventListener("click", () => {
    if (current > 0) { concealPasswords(); showStep(current - 1); }
  });
  form.addEventListener("submit", event => {
    if (submitting) { event.preventDefault(); return; }
    if (current < stages.length - 1) { event.preventDefault(); advance(); return; }
    for (let i = 0; i < stages.length; i++) {
      const invalid = validateStage(i);
      if (invalid) {
        event.preventDefault();
        showStep(i, false);
        invalid.focus();
        return;
      }
    }
    concealPasswords();
    submitting = true;
    submit.disabled = true;
    back.disabled = true;
    spinner.hidden = false;
    submitLabel.textContent = "Creating account…";
    status.textContent = "Creating account.";
    form.setAttribute("aria-busy", "true");
  });
  window.addEventListener("pageshow", () => {
    submitting = false;
    submit.disabled = false;
    back.disabled = false;
    spinner.hidden = true;
    submitLabel.textContent = "Create account";
    status.textContent = "";
    form.removeAttribute("aria-busy");
    concealPasswords();
  });
  // All fields remain enabled and are sent in one CSRF-protected POST.
  // Without JS, all sections and the native submit button remain visible.
  form.noValidate = true;
  progress.hidden = false;
  const serverError = stages.findIndex(stage => stage.dataset.hasErrors === "true");
  showStep(serverError < 0 ? 0 : serverError, false);
})();
