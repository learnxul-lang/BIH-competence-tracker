(() => {
  "use strict";
  const count = document.getElementById("item-count");
  const temperature = document.getElementById("temperature");
  const countOutput = document.getElementById("item-output");
  const tempOutput = document.getElementById("temperature-output");
  if (!count || !temperature || !countOutput || !tempOutput) return;
  const render = () => {
    countOutput.textContent = String(Number(count.value));
    tempOutput.textContent = Number(temperature.value).toFixed(2) + " °C";
  };
  count.addEventListener("input", render);
  temperature.addEventListener("input", render);
  render();
})();
