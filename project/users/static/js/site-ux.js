"use strict";
(() => {
  const menu = document.querySelector(".site-menu");
  if (menu) {
    const toggle = menu.querySelector("summary");
    document.addEventListener("keydown", event => {
      if (event.key === "Escape" && menu.open) { menu.open = false; toggle.focus(); }
    });
    document.addEventListener("click", event => {
      if (menu.open && !menu.contains(event.target)) menu.open = false;
    });
    matchMedia("(min-width: 1050px)").addEventListener("change", () => { menu.open = false; });
  }
  // Practice answers are temporary, same-tab data, never official scores.
  document.querySelectorAll(".site-logout").forEach(form => form.addEventListener("submit", () => {
    try {
      for (let i=sessionStorage.length-1;i>=0;i--) {
        const key=sessionStorage.key(i);
        if (key && key.startsWith("bih-practice:")) sessionStorage.removeItem(key);
      }
    } catch (_) {}
  }));
})();
