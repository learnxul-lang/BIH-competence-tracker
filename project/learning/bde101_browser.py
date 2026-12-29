"""Exercise all sixty-five BDE101 teaching pages using a real browser."""
from urllib.parse import urlsplit

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings
from playwright.sync_api import sync_playwright, expect

from .bde101 import teaching

HOST = "learn.beaconinnovationhub.co.za"


@override_settings(ALLOWED_HOSTS=[HOST, "localhost", "127.0.0.1"], BIH_PUBLIC_LEARNING_ENABLED=True)
class BDE101Browser(StaticLiveServerTestCase):
    def test_published_module_navigation_and_simulations(self):
        port = urlsplit(self.live_server_url).port
        base = f"http://{HOST}:{port}"
        with sync_playwright() as p:
            browser = p.chromium.launch(args=[f"--host-resolver-rules=MAP {HOST} 127.0.0.1", "--no-proxy-server"])
            context = browser.new_context(viewport={"width": 360, "height": 800}, reduced_motion="reduce")
            context.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(base + "/fields/back-end/", wait_until="domcontentloaded")
            expect(page.get_by_text("65 of 69 lessons available")).to_be_visible()
            page.get_by_role("link", name="Open course").click()
            for module in ("00", "01", "02", "03", "04", "05", "06", "07", "08"):
                page.goto(base + "/learn/bde101/", wait_until="domcontentloaded")
                page.get_by_role("link", name=f"Start Module {module}").click()
                rows = teaching(module)["lessons"]
                for index, row in enumerate(rows):
                    with self.subTest(lesson=row["id"]):
                        expected_url = base + "/learn/bde101/lesson/" + row["slug"] + "/"
                        if page.url != expected_url:
                            page.goto(expected_url, wait_until="domcontentloaded")
                        expect(page.get_by_role("heading", name=row["title"], exact=True)).to_be_visible()
                        if module in ("02", "03", "04", "05", "06", "07", "08"):
                            expect(page.locator("[data-bde-visual]")).to_have_count(3)
                            if "visual_model" in row:
                                model_select = page.locator("[data-bde-model-select]")
                                expect(model_select).to_be_visible()
                                last_case = row["visual_model"]["cases"][-1]
                                model_select.select_option(str(len(row["visual_model"]["cases"]) - 1))
                                expect(page.locator("[data-bde-model-case]").last).to_be_visible()
                                expect(page.locator("[data-bde-model-case]").first).not_to_be_visible()
                                expect(page.locator("[data-bde-model-status]")).to_contain_text(last_case["label"])
                                expect(page.locator("[data-bde-model-case]").last).to_contain_text(last_case["result"])
                        select = page.locator("[data-bde-select]")
                        expect(select).to_be_visible()
                        select.select_option("2")
                        scenario = page.locator('[data-bde-scenario="2"]')
                        expect(scenario).to_be_visible()
                        expect(page.locator('[data-bde-scenario="0"]')).not_to_be_visible()
                        expect(page.locator("[data-bde-status]")).to_contain_text("Step 1")
                        steps = row["simulation"]["scenarios"][2]["steps"]
                        for step_index in range(1, len(steps)):
                            page.get_by_role("button", name="Next step").click()
                            expect(page.locator("[data-bde-status]")).to_contain_text(f"Step {step_index + 1}")
                        expect(scenario.locator("[data-bde-outcome]")).to_be_visible()
                        expect(page.get_by_role("button", name="Next step")).to_be_disabled()
                        page.get_by_role("button", name="Previous step").click()
                        expect(scenario.locator("[data-bde-outcome]")).not_to_be_visible()
                        page.get_by_role("button", name="Reset").click()
                        expect(page.locator("[data-bde-status]")).to_contain_text("Step 1")
                        question = page.locator("[data-bde-question]").first
                        question.locator("summary").click()
                        expect(question.locator("details p")).to_be_visible()
                        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 360, row["id"])
                        page.set_viewport_size({"width": 320, "height": 800})
                        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 320, row["id"])
                        page.set_viewport_size({"width": 360, "height": 800})
                        if index < len(rows) - 1:
                            page.get_by_role("link", name="Next lesson").click()
                            expect(page).to_have_url(base + "/learn/bde101/lesson/" + rows[index + 1]["slug"] + "/")
                expect(page.get_by_role("link", name="Module readiness project")).to_be_visible()
            self.assertEqual(errors, [])
            offline = browser.new_context(java_script_enabled=False, viewport={"width": 360, "height": 800})
            static = offline.new_page()
            static.goto(base + "/learn/bde101/lesson/" + rows[-1]["slug"] + "/", wait_until="domcontentloaded")
            for scenario in static.locator("[data-bde-scenario]").all():
                expect(scenario).to_be_visible()
            expect(static.locator("[data-bde-controls]")).not_to_be_visible()
            for case in static.locator("[data-bde-model-case]").all():
                expect(case).to_be_visible()
            expect(static.locator("[data-bde-model-controls]")).not_to_be_visible()
            browser.close()
