/* Public visual comparisons: no network, persistence, assessment or code execution. */
(() => {
  "use strict";
  for (const visual of document.querySelectorAll("[data-clarity-visual]")) {
    const choice = visual.querySelector("[data-clarity-choice]");
    const controls = visual.querySelector("[data-clarity-controls]");
    const states = Array.from(visual.querySelectorAll("[data-clarity-state]"));
    if (!choice || !controls || states.length < 2) continue;
    const render = () => {
      for (const state of states) state.hidden = state.dataset.clarityState !== choice.value;
    };
    choice.addEventListener("change", render);
    render();
    controls.hidden = false;
  }
})();
