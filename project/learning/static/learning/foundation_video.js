"use strict";
(() => {
  const root = document.querySelector("[data-foundation-workspace]");
  if (!root) return;
  const cards = [...root.querySelectorAll("[data-fv-video]")];
  let active = null;
  function close(card, restoreFocus = false) {
    const slot = card.querySelector("[data-fv-player]");
    const play = card.querySelector("[data-fv-video-play]");
    slot.replaceChildren();
    slot.hidden = true;
    card.querySelector("[data-fv-video-close]").hidden = true;
    play.hidden = false;
    if (active === card) active = null;
    if (restoreFocus) play.focus();
  }
  for (const card of cards) {
    const id = card.dataset.videoId;
    if (!/^[A-Za-z0-9_-]{11}$/.test(id || "")) continue;
    const play = card.querySelector("[data-fv-video-play]");
    const closeButton = card.querySelector("[data-fv-video-close]");
    const slot = card.querySelector("[data-fv-player]");
    if (!play || !closeButton || !slot) continue;
    play.hidden = false;
    play.addEventListener("click", event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button > 0) return;
      event.preventDefault();
      if (active === card) return;
      if (active) close(active);
      const frame = document.createElement("iframe");
      frame.title = "YouTube: " + card.querySelector("[data-fv-video-title]").textContent.trim();
      frame.referrerPolicy = "strict-origin";
      frame.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
      frame.allowFullscreen = true;
      // Fixed origin and strict ID validation. Native YouTube controls/attribution.
      const start=Number(card.dataset.videoStart), end=Number(card.dataset.videoEnd);
      const segment=Number.isInteger(start)&&Number.isInteger(end)&&start>=0&&end>start&&end<=86400?"&start="+start+"&end="+end:"";
      frame.src = "https://www.youtube-nocookie.com/embed/" + id + "?autoplay=1&playsinline=1&rel=0"+segment;
      slot.replaceChildren(frame);
      slot.hidden = false;
      play.hidden = true;
      closeButton.hidden = false;
      active = card;
      closeButton.focus();
    });
    closeButton.addEventListener("click", () => close(card, true));
  }
  window.addEventListener("pagehide", () => { if (active) close(active); });
})();
