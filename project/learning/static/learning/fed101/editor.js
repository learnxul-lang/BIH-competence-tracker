(function () {
  "use strict";
  const keys = ["html", "css", "js"];
  const outline = document.querySelector("[data-fed-outline]");
  if (outline && window.matchMedia("(max-width: 800px)").matches) outline.open = false;
  document.querySelectorAll("[data-fed-editor]").forEach(root => {
    const source = document.getElementById(root.dataset.example);
    if (!source) return;
    const initial = JSON.parse(source.textContent);
    const fields = Object.fromEntries(keys.map(key => [key, root.querySelector('[name="' + key + '"]')]));
    const preview = root.querySelector("[data-fed-preview]");
    const status = root.querySelector("[data-fed-status]");
    let frame = null, pending = null;
    function reset() { keys.forEach(key => { fields[key].value = initial[key] || ""; }); }
    function stop() {
      if (frame) frame.remove();
      frame = null;
      pending = null;
      status.textContent = "Preview closed.";
    }
    reset();
    // Sandbox iframe has an opaque origin. Do not pass auth/session data or
    // read messages as HTML. Only send editor content to the exact child window.
    window.addEventListener("message", event => {
      if (!frame || event.source !== frame.contentWindow || event.origin !== "null") return;
      if (event.data && event.data.type === "fed101-ready" && pending) {
        frame.contentWindow.postMessage({type: "fed101-run", code: pending}, "*");
        pending = null;
        status.textContent = "Preview running; results are not grades.";
      } else if (event.data && event.data.type === "fed101-error" && typeof event.data.message === "string") {
        status.textContent = "Preview error: " + event.data.message.slice(0, 300);
      }
    });
    root.querySelector("[data-fed-run]").addEventListener("click", () => {
      stop();
      pending = Object.fromEntries(keys.map(key => [key, fields[key].value]));
      frame = document.createElement("iframe");
      frame.setAttribute("sandbox", "allow-scripts");
      frame.setAttribute("referrerpolicy", "no-referrer");
      frame.setAttribute("title", "Local HTML, CSS and JavaScript preview");
      frame.src = root.dataset.runner;
      preview.append(frame);
      status.textContent = "Starting local preview…";
    });
    root.querySelector("[data-fed-stop]").addEventListener("click", stop);
    const resetButton = root.querySelector("[data-fed-reset]");
    if (resetButton) resetButton.addEventListener("click", () => { stop(); reset(); });
  });
})();
