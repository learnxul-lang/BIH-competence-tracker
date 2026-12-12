/* Progressive enhancement: the standard Django POST works without JavaScript. */
(() => {
  "use strict";
  const form = document.getElementById("bih-login-form");
  const toggle = document.getElementById("bih-password-toggle");
  const submit = document.getElementById("bih-login-submit");
  const label = document.getElementById("bih-login-button-label");
  const status = document.getElementById("bih-login-status");
  if (!form || !toggle || !submit || !label || !status) return;
  const password = document.getElementById(toggle.getAttribute("aria-controls"));
  const spinner = submit.querySelector(".bih-login-spinner");
  if (!password || !spinner) return;

  function conceal() {
    password.type = "password";
    toggle.setAttribute("aria-pressed", "false");
  }
  function resetSubmission() {
    submit.disabled = false;
    spinner.hidden = true;
    label.textContent = "Sign in";
    status.textContent = "";
    form.removeAttribute("aria-busy");
    conceal();
  }

  toggle.hidden = false;
  password.parentElement.classList.add("bih-password-enhanced");
  toggle.addEventListener("click", () => {
    if (password.type === "password") {
      password.type = "text";
      toggle.setAttribute("aria-pressed", "true");
    } else {
      conceal();
    }
  });

  form.addEventListener("submit", (event) => {
    if (event.defaultPrevented) return;
    if (submit.disabled) {
      event.preventDefault();
      return;
    }
    conceal();
    submit.disabled = true;
    spinner.hidden = false;
    label.textContent = "Signing in…";
    status.textContent = "Signing in. Please wait.";
    form.setAttribute("aria-busy", "true");
  });
  window.addEventListener("pageshow", resetSubmission);
})();
