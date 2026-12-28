/* Display only. The server owns deadline and accepts no late responses. */
(() => {
  const el = document.getElementById('gateway-countdown');
  if (!el) return;
  const start = performance.now();
  const duration = Number(el.dataset.seconds);
  if (!Number.isFinite(duration) || duration < 0) return;
  function update() {
    const remaining = Math.max(0, duration - Math.floor((performance.now() - start) / 1000));
    el.textContent = 'Time remaining: ' + Math.floor(remaining / 60) + ':' + String(remaining % 60).padStart(2, '0');
    if (remaining === 0) {
      clearInterval(timer);
      el.textContent = 'Time ended. Reload to see the last saved responses.';
    }
  }
  const timer = setInterval(update, 1000);
  update();
})();
