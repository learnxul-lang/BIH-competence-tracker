"use strict";
// The native disclosure remains operable without JavaScript. Default closed on
// narrow displays, open on desktop; never intercept field links or GET forms.
(() => {
  const drawer = document.querySelector("[data-field-drawer]");
  if (!drawer) return;
  const compact = matchMedia("(max-width: 720px)");
  const sync = () => { drawer.open = !compact.matches; };
  compact.addEventListener("change", sync);
  sync();
  drawer.addEventListener("keydown", event => {
    if (event.key === "Escape" && drawer.open) {
      drawer.open = false;
      drawer.querySelector("summary").focus();
    }
  });
})();
