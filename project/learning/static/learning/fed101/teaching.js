/* Public teaching models only. No network, execution of arbitrary code, grades or storage. */
(() => {
    "use strict";
    const root = document.querySelector("[data-fed-visual]");
    if (!root) return;
    const data = JSON.parse(document.getElementById("fed-teaching-visual").textContent);
    const q = selector => root.querySelector(selector);
    const set = (selector, value) => { q(selector).textContent = value; };
    const result = value => set("[data-fed-model-result]", value);
    if (data.kind === "scenario") {
        const select = q("#fed-scenario");
        const update = () => {
            const state = data.states[Number(select.value)];
            const nodes = state.nodes.map(node => {
                const card = document.createElement("div");
                const title = document.createElement("strong");
                title.textContent = node.name;
                const description = document.createElement("span");
                description.textContent = node.value;
                card.append(title, description);
                return card;
            });
            q("[data-fed-nodes]").replaceChildren(...nodes);
            result(state.explanation);
        };
        select.addEventListener("change", update);
        update();
        q("[data-fed-fallback]").open = false;
    } else if (data.kind === "form") {
        q("#fed-validate").addEventListener("click", () => {
            const email = q("#fed-example-email"), consent = q("#fed-example-consent");
            if (email.validity.valueMissing) result("Invalid: email is required.");
            else if (!email.validity.valid) result("Invalid: enter an email-shaped address.");
            else if (!consent.validity.valid) result("Invalid: example consent is required.");
            else result("Valid in this browser. Nothing was submitted; server checks would still be needed.");
        });
        result("Check validation to inspect the current inputs.");
    } else if (data.kind === "box") {
        const update = () => {
            const width = Number(q("#fed-box-width").value);
            const padding = Number(q("#fed-box-padding").value);
            const border = Number(q("#fed-box-border").value);
            const sizing = q("#fed-box-sizing").value;
            const extra = 2 * (padding + border);
            const content = sizing === "content-box" ? width : Math.max(0, width - extra);
            const outer = content + extra;
            set("#fed-width-value", width + "px");
            set("#fed-padding-value", padding + "px");
            set("#fed-border-value", border + "px");
            set("[data-fed-box-border]", border + "px each side");
            set("[data-fed-box-padding]", padding + "px each side");
            set("[data-fed-box-content]", content + "px");
            result("Content width: " + content + "px · Border-box width: " + outer + "px");
        };
        q("[data-fed-interactive]").addEventListener("input", update);
        update();
    } else if (data.kind === "layout") {
        const update = () => {
            const width = Number(q("#fed-layout-width").value);
            const count = Math.min(4, Math.max(1, Math.floor((width + 12) / (180 + 12))));
            set("#fed-layout-value", width + "px");
            q("[data-fed-layout]").className = "fed-model-grid fed-columns-" + count;
            result(count + (count === 1 ? " track fits" : " tracks fit") + " at " + width + "px");
        };
        q("#fed-layout-width").addEventListener("input", update);
        update();
    } else if (data.kind === "logic") {
        const update = () => {
            const raw = q("#fed-raw-sessions").value.trim();
            const number = Number(raw);
            const valid = raw !== "" && Number.isInteger(number) && number >= 0 && number <= 20;
            set("[data-fed-converted]", raw === "" ? "Not converted (blank)" : String(number));
            set("[data-fed-valid]", valid ? "Valid integer 0–20" : "Invalid: supply an integer 0–20");
            result(valid ? "Session fee: R" + number * 50 : "No calculation performed.");
        };
        q("#fed-raw-sessions").addEventListener("input", update);
        update();
    } else if (data.kind === "search") {
        const courses = [
            ["HTML Basics", "Structure"], ["CSS Grid", "Style"],
            ["CSS Focus", "Style"], ["JavaScript APIs", "Logic"]
        ];
        const update = () => {
            const term = q("#fed-directory-query").value.trim().toLowerCase();
            const category = q("#fed-directory-category").value;
            const matches = courses.filter(([name, group]) =>
                name.toLowerCase().includes(term) && (!category || group === category));
            q("[data-fed-directory]").replaceChildren(...matches.map(([name, group]) => {
                const li = document.createElement("li");
                li.textContent = name + " — " + group;
                return li;
            }));
            result(matches.length + (matches.length === 1 ? " matching course" : " matching courses"));
        };
        q("#fed-directory-query").addEventListener("input", update);
        q("#fed-directory-category").addEventListener("change", update);
        update();
    } else {
        return;
    }
    q("[data-fed-interactive]").hidden = false;
    if (data.kind !== "scenario") q("[data-fed-fallback]").hidden = true;
})();
