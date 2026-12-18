"""V1.4 source registry sweep plus independent result checks."""
import re
from pathlib import Path
from django.contrib.staticfiles import finders
from django.test import SimpleTestCase
from playwright.sync_api import sync_playwright, expect

class SimulationV14Browser(SimpleTestCase):
    def test_registry_controls_and_code(self):
        source = Path(finders.find("public_learning/v22_source.js"))
        ids = re.findall(r"add\('([^']+)'", source.read_text(encoding="utf-8"))
        self.assertEqual(len(ids), 53)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width":360,"height":800}, reduced_motion="reduce")
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.set_content('<body class="public-classroom-v13"><main class="v22-reader">' + "".join(f'<section class="v22-demo" data-v22-demo="{i}"></section>' for i in ids) + '</main></body>')
            page.add_style_tag(path=finders.find('learning/chat_simulations.css'))
            page.add_style_tag(path=finders.find('learning/public_classroom_v13.css'))
            page.add_style_tag(path=finders.find('learning/reading_preferences.css'))
            page.add_style_tag(path=finders.find('learning/simulation_v154.css'))
            page.add_script_tag(path=source)
            cards = page.locator("[data-sim-layout]")
            expect(cards).to_have_count(len(ids))
            run = page.locator(".sim-run").first
            expect(run).to_have_css("background-color", "rgb(87, 40, 206)")
            self.assertGreaterEqual(run.bounding_box()["height"], 44)
            page.locator("body").evaluate("(el) => el.dataset.rpTheme = 'dark'")
            expect(cards.first).to_have_css("background-color", "rgb(255, 255, 255)")
            coverage = page.evaluate("""() => Array.from(document.querySelectorAll('[data-sim-layout]')).map(root => {
                const result=root.querySelector('.result');let cases=0;
                for(const control of root.querySelectorAll('.controls input,.controls select')){
                    const original=control.value;
                    const values=control.tagName==='SELECT'?Array.from(control.options,o=>o.value):control.type==='range'?[control.min,control.max]:['','invalid'];
                    for(const value of values){control.value=value;control.dispatchEvent(new Event('input',{bubbles:true}));if(!result.textContent.trim())throw Error(root.dataset.v22Demo+': empty result');cases++;}
                    control.value=original;control.dispatchEvent(new Event('input',{bubbles:true}));
                }
                root.querySelector('.chat-sim-reset')?.click();
                return [root.dataset.v22Demo,root.dataset.simLayout,cases];
            })""")
            self.assertEqual({x[0] for x in coverage}, set(ids))
            self.assertEqual({x[1] for x in coverage}, {"canvas","instrument","code","explorer","dashboard"})
            self.assertTrue(all(x[2]>0 for x in coverage))
            def experiment(id, code, expected):
                card=page.locator(f'[data-v22-demo="{id}"]')
                panel=card.locator(".sim-code-panel")
                panel.locator("textarea").fill(code)
                panel.get_by_role("button",name="Run code").click()
                expect(panel.get_by_role("status")).to_have_text("Simulation updated.")
                expect(card.locator(".result")).to_contain_text(expected)
                return card,panel
            card,panel=experiment("numpy-multiply",'n = 1 + 2\noperator = "+"',"[13,23,33]")
            expect(card.locator("input[type=range]")).to_have_value("3")
            expect(card.locator("select")).to_have_value("+")
            panel.locator("textarea").fill("n = 1 / 0\noperator = \"*\"")
            panel.get_by_role("button",name="Run code").click()
            expect(panel.get_by_role("status")).to_contain_text("Division by zero")
            expect(card.locator(".result")).to_contain_text("[13,23,33]")
            panel.locator("textarea").fill("n = alert(1)\noperator = \"*\"")
            panel.get_by_role("button",name="Run code").click()
            expect(panel.get_by_role("status")).to_contain_text("Expected")
            card,panel=experiment("discrete","n = 2 * 4","8")
            expect(card.locator("svg")).to_have_attribute("aria-label","8 individual warehouse boxes")
            card.locator(".chat-sim-reset").click()
            expect(panel.locator("textarea")).to_have_value("n = 5")
            experiment("packing","n = 23\nc = 2 + 3","Remaining products")
            experiment("conditional","cpu = 45 * 2","Critical")
            experiment("mask-trace","t = 200","220")
            self.assertFalse(errors,errors)
            browser.close()

    def test_sql_filter_code_updates_same_visual(self):
        import json
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width":360,"height":800})
            errors = []
            page.on("pageerror",lambda error:errors.append(str(error)))
            fixture=[{"id":"filter-test","kind":"filter","title":"Filter products"}]
            page.set_content('<body class="public-classroom-v13"><textarea id="sql-code" readonly></textarea><script type="application/json" id="sql-visuals">'+json.dumps(fixture)+'</script><div id="sql-visual-cards"></div></body>')
            page.add_style_tag(path=finders.find("learning/simulation_v154.css"))
            page.add_script_tag(path=finders.find("learning/sql_mastery.js"))
            card=page.locator(".sql-visual")
            editor=card.locator(".sim-code-panel textarea")
            run=card.get_by_role("button",name="Run query")
            editor.fill("SELECT product_name,price,stock FROM products WHERE price <= 200 AND stock>0 ORDER BY price DESC,product_id;")
            run.click()
            expect(card.locator(".sql-result table tbody tr")).to_have_count(1)
            expect(card.locator(".sql-result table")).to_contain_text("Mouse")
            expect(card.locator("input[type=range]")).to_have_value("200")
            expect(card.locator("select").nth(1)).to_have_value("DESC")
            editor.fill("DROP TABLE products;")
            run.click()
            expect(card.locator(".sim-code-panel").get_by_role("status")).to_contain_text("Unsupported query")
            expect(card.locator(".sql-result table tbody tr")).to_have_count(1)
            card.locator("input[type=range]").fill("500")
            expect(editor).to_have_value("SELECT product_name,price,stock FROM products WHERE price <= 500 AND stock>0 ORDER BY price DESC,product_id;")
            expect(card.locator(".sql-result table tbody tr")).to_have_count(3)
            self.assertFalse(errors,errors)
            browser.close()

