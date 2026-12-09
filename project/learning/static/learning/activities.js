"use strict";
(() => {
  const form = document.getElementById("lesson-checklist-form");
  if (!form) return;
  const boxes = Array.from(document.querySelectorAll("input[data-check-key]"));
  const count = document.querySelector("[data-check-count]");
  const progress = document.querySelector("[data-check-progress]");
  const status = form.querySelector("[data-check-status]");
  const button = form.querySelector("[data-save-checklist]");
  let queue = Promise.resolve(), pending = 0;
  boxes.forEach(box => box.addEventListener("change", () => {
    const state = box.checked;
    box.disabled = true;
    button.disabled = true;
    pending++;
    status.textContent = "Saving checklist…";
    queue = queue.then(async () => {
      let ok = false;
      try {
        const body = new FormData();
        body.set("csrfmiddlewaretoken", form.elements.csrfmiddlewaretoken.value);
        body.set("revision", form.elements.revision.value);
        body.set("action", "toggle");
        body.set("activity_key", box.dataset.checkKey);
        body.set("state", state ? "1" : "0");
        const response = await fetch(form.action, {method:"POST", credentials:"same-origin", body});
        if (!response.ok) throw new Error("Save failed");
        const data = await response.json();
        if (data.saved !== true) throw new Error("Save failed");
        count.textContent = String(data.count);
        progress.value = data.count;
        status.textContent = "Checklist saved.";
        ok = true;
      } catch (_) {
        box.checked = !state;
        status.textContent = "Could not save this item. Try again or use Save checklist.";
      } finally {
        box.disabled = false;
        pending--;
        button.disabled = pending > 0;
        if (pending > 0 && ok) status.textContent = "Saving checklist…";
      }
    });
  }));
  // An explicit save remains available without JavaScript. Do not allow a
  // bulk save while individual requests are still being processed.
  form.addEventListener("submit", event => { if (pending > 0) event.preventDefault(); });
})();
