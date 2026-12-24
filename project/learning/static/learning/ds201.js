(() => {
  "use strict";
  const panel = document.querySelector("[data-sampling]");
  if (!panel) return;
  const scores = Array.from(panel.querySelectorAll("[data-score]"));
  const population = scores.map(node => Number(node.dataset.score));
  const samples = {balanced:[48,55,75,87],high:[75,81,87,97],low:[42,48,50,55]};
  const interpretations = {
    balanced:"Selected scores cover a wider range; this sample happens to be closer to the population mean. This is not a random sample and is not necessarily representative.",
    high:"Selecting only high-performing participants overestimates the population mean.",
    low:"Selecting only low-performing participants underestimates the population mean."
  };
  const mean = values => values.reduce((sum, value) => sum + value, 0) / values.length;
  function update() {
    const selected = panel.querySelector("input[name=sampling-choice]:checked");
    if (!selected || !Object.prototype.hasOwnProperty.call(samples, selected.value)) return;
    const sample = samples[selected.value];
    const average = mean(population), estimate = mean(sample);
    scores.forEach(node => {
      const active = sample.includes(Number(node.dataset.score));
      node.classList.toggle("selected", active);
      node.setAttribute("aria-label", node.dataset.score + (active ? ", selected" : ", not selected"));
    });
    panel.querySelector("[data-population-mean]").textContent = average.toFixed(2) + "%";
    panel.querySelector("[data-sample-mean]").textContent = estimate.toFixed(2) + "%";
    panel.querySelector("[data-error]").textContent = (estimate - average).toFixed(2) + " percentage points";
    panel.querySelector("[data-interpretation]").textContent = interpretations[selected.value];
  }
  panel.querySelectorAll("input[name=sampling-choice]").forEach(input => input.addEventListener("change", update));
  update();
})();