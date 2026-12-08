"use strict";
document.querySelectorAll(".video-thumbnail img").forEach((image) => {
  const fallback = () => { image.hidden = true; };
  image.addEventListener("error", fallback, {once: true});
  if (image.complete && image.naturalWidth === 0) fallback();
});
document.querySelectorAll(".load-video").forEach((button) => {
  button.addEventListener("click", async () => {
    const card = button.closest(".lesson-video");
    const player = card.querySelector(".lesson-player");
    const status = card.querySelector(".video-status");
    const id = card.dataset.videoId;
    if (!/^[A-Za-z0-9_-]{11}$/.test(id)) return;
    button.disabled = true;
    status.textContent = "Checking availability and original creator…";
    try {
      const response = await fetch(button.dataset.metadataUrl, {credentials: "same-origin", cache: "no-store"});
      if (!response.ok) throw new Error("Unavailable");
      const data = await response.json();
      if (!data.available) throw new Error("Unavailable");
      const iframe = document.createElement("iframe");
      iframe.src = "https://www.youtube-nocookie.com/embed/" + id;
      iframe.title = String(data.title || "YouTube video");
      iframe.referrerPolicy = "strict-origin-when-cross-origin";
      iframe.allow = "encrypted-media; picture-in-picture; fullscreen";
      iframe.allowFullscreen = true;
      iframe.setAttribute("allowfullscreen", "");
      player.replaceChildren(iframe);
      player.classList.add("loaded");
      iframe.focus();
      status.textContent = "Original creator: " + String(data.creator) + " · YouTube. If playback is restricted, use the original link below.";
    } catch (_) {
      status.textContent = "Embedded availability could not be verified. Open the original YouTube link or try again.";
      button.disabled = false;
    }
  });
});
