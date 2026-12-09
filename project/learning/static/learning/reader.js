"use strict";
(() => {
  const root = document.querySelector("[data-academic-reader]");
  if (!root) return;
  const note = root.querySelector("#study-note");
  const toolbar = root.querySelector(".reader-toolbar");
  const progress = root.querySelector("[data-reader-progress]");
  const label = root.querySelector("[data-reader-position]");
  const print = root.querySelector("[data-reader-print]");
  if (print) { print.hidden = false; print.addEventListener("click", () => window.print()); }
  for (const link of root.querySelectorAll('a[href="#publication-review"],a[href="#learning-record"]')) {
    link.addEventListener("click", () => {
      const panel = document.getElementById(link.getAttribute("href").slice(1));
      if (panel && panel.tagName === "DETAILS") panel.open = true;
    });
  }
  if (!note || !toolbar || !progress || !label) return;
  progress.hidden = false;
  label.closest(".reader-position").hidden = false;
  const sections = Array.from(note.querySelectorAll("h2[id],h3[id]"));
  const links = Array.from(root.querySelectorAll(".reader-section-link"));
  let pending = false;
  const measure = () => {
    pending = false;
    const rect = note.getBoundingClientRect();
    const bottom = window.innerHeight;
    const value = Math.round(Math.min(1, Math.max(0, (bottom - rect.top) / Math.max(1, rect.height))) * 100);
    progress.value = value;
    label.textContent = value + "%";
    const top = Math.max(0, toolbar.getBoundingClientRect().bottom);
    let active = "";
    for (const section of sections) { if (section.getBoundingClientRect().top <= top + 40) active = section.id; else break; }
    for (const link of links) { if (link.getAttribute("href") === "#" + active) link.setAttribute("aria-current", "location"); else link.removeAttribute("aria-current"); }
  };
  const schedule = () => { if (!pending) { pending = true; requestAnimationFrame(measure); } };
  for (const link of links) link.addEventListener("click", () => { link.closest("details").open = false; schedule(); });
  window.addEventListener("scroll", schedule, {passive:true});
  window.addEventListener("resize", schedule);
  if (typeof ResizeObserver !== "undefined") new ResizeObserver(schedule).observe(note);
  measure();
})();
