(function () {
  "use strict";
  // This code only runs in the explicitly sandboxed iframe. It cannot read
  // the parent document/cookies. Runtime CSP restricts network requests.
  if (window.parent === window) {
    document.getElementById("fed-preview-root").textContent = "Open the lesson or laboratory to use this preview.";
    return;
  }
  let ran = false;
  window.addEventListener("message", event => {
    if (ran || event.source !== window.parent || event.origin !== window.location.origin ||
        !event.data || event.data.type !== "fed101-run") return;
    const code = event.data.code;
    if (!code || [["html",6000],["css",4000],["js",6000]].some(([key, max]) =>
      typeof code[key] !== "string" || code[key].length > max)) return;
    ran = true;
    const root = document.getElementById("fed-preview-root");
    const style = document.createElement("style");
    style.textContent = code.css;
    document.head.append(style);
    // User markup is intentionally interpreted ONLY within this opaque sandbox.
    root.innerHTML = code.html;
    try {
      // User code is executed only on request in this local sandbox, not Django.
      new Function(code.js)();
    } catch (error) {
      window.parent.postMessage({type:"fed101-error",message:String(error)}, event.origin);
    }
  });
  window.parent.postMessage({type:"fed101-ready"}, window.location.origin);
})();
