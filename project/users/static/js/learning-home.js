"use strict";
// Decorative CSS motion only; all navigation works without JavaScript.
(() => {
  const hero = document.querySelector("[data-living-circuit]");
  const toggle = hero?.querySelector("[data-circuit-toggle]");
  if (!hero || !toggle) return;
  const preference = window.matchMedia("(prefers-reduced-motion: reduce)");
  const key = "bih-learning-motion-paused";
  let paused = false, visible = true;
  try { paused = localStorage.getItem(key) === "1"; } catch (_) {}
  function sync() {
    hero.classList.toggle("bl-animated", !preference.matches);
    hero.classList.toggle("bl-paused", paused);
    hero.classList.toggle("bl-offscreen", !visible || document.hidden);
    toggle.hidden = preference.matches;
    toggle.setAttribute("aria-pressed", String(paused));
    toggle.textContent = paused ? "Resume animation" : "Pause animation";
  }
  toggle.addEventListener("click", () => {
    paused = !paused;
    try { localStorage.setItem(key, paused ? "1" : "0"); } catch (_) {}
    sync();
  });
  preference.addEventListener("change", sync);
  document.addEventListener("visibilitychange", sync);
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(entries => { visible = entries[0].isIntersecting; sync(); }).observe(hero);
  }
  sync();
})();
