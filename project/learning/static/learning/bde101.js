/* Deterministic, local teaching walkthroughs. No network, code execution or saved progress. */
(function () {
    "use strict";
    document.querySelectorAll("[data-bde-demo]").forEach((demo) => {
        const controls = demo.querySelector("[data-bde-controls]");
        const select = demo.querySelector("[data-bde-select]");
        const previous = demo.querySelector("[data-bde-prev]");
        const next = demo.querySelector("[data-bde-next]");
        const reset = demo.querySelector("[data-bde-reset]");
        const status = demo.querySelector("[data-bde-status]");
        const scenarios = Array.from(demo.querySelectorAll("[data-bde-scenario]"));
        if (!controls || !select || !previous || !next || !reset || !status || !scenarios.length) return;
        let chosen = 0;
        let current = 0;
        const steps = () => Array.from(scenarios[chosen].querySelectorAll("[data-bde-step]"));
        function render() {
            scenarios.forEach((scenario, index) => { scenario.hidden = index !== chosen; });
            const items = steps();
            current = Math.max(0, Math.min(current, items.length - 1));
            items.forEach((item, index) => {
                item.classList.toggle("bde-step-active", index === current);
                item.classList.toggle("bde-step-done", index < current);
                if (index === current) item.setAttribute("aria-current", "step");
                else item.removeAttribute("aria-current");
            });
            const outcome = scenarios[chosen].querySelector("[data-bde-outcome]");
            if (outcome) outcome.hidden = current !== items.length - 1;
            previous.disabled = current <= 0;
            next.disabled = current >= items.length - 1;
            status.textContent = "Step " + (current + 1) + " of " + items.length + ": " + items[current].querySelector("strong").textContent;
        }
        select.addEventListener("change", () => {
            const index = Number(select.value);
            if (!Number.isInteger(index) || index < 0 || index >= scenarios.length) return;
            chosen = index;
            current = 0;
            render();
        });
        previous.addEventListener("click", () => { current -= 1; render(); });
        next.addEventListener("click", () => { current += 1; render(); });
        reset.addEventListener("click", () => { current = 0; render(); });
        controls.hidden = false;
        render();
    });
})();
