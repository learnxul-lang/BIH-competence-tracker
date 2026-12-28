"""Real-browser smoke coverage for every FED101 lesson and the local preview."""
from urllib.parse import urlsplit
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings
from playwright.sync_api import sync_playwright, expect
from .fed101 import catalogue

HOST = "learn.beaconinnovationhub.co.za"


@override_settings(ALLOWED_HOSTS=[HOST, "localhost", "127.0.0.1"],
                   BIH_PUBLIC_LEARNING_ENABLED=True, BIH_FED101_ENABLED=True,
                   BIH_FED101_INDEX=False, ENVIRONMENT="test")
class FED101Browser(StaticLiveServerTestCase):
    def test_lessons_local_runtime_and_mobile(self):
        port = urlsplit(self.live_server_url).port
        base = f"http://{HOST}:{port}"
        with sync_playwright() as p:
            browser = p.chromium.launch(args=[f"--host-resolver-rules=MAP {HOST} 127.0.0.1", "--no-proxy-server"])
            page = browser.new_page(viewport={"width":1280,"height":880})
            errors=[]
            page.on("pageerror",lambda error: errors.append(str(error)))
            for row in catalogue()["units"]:
                with self.subTest(unit=row["code"]):
                    page.goto(base + "/learn/fed101/lesson/" + row["slug"] + "/",wait_until="domcontentloaded")
                    expect(page.get_by_role("heading",name=row["title"],exact=True)).to_be_visible()
                    page.get_by_role("button",name="Run preview").click()
                    expect(page.locator("[data-fed-status]")).to_contain_text("Preview running")
                    frame=page.frame_locator('iframe[title="Local HTML, CSS and JavaScript preview"]')
                    expect(frame.locator("#fed-preview-root").locator(":scope > *").first).to_be_visible()
                    expect(page.locator("iframe")).to_have_attribute("sandbox","allow-scripts")
                    if row["code"] == "W00":
                        frame.get_by_role("button",name="Show details").click()
                        expect(frame.locator("#status")).to_have_text("Saturday: HTML workshop.")
                        page.locator("#fed-html").fill("<h1>Changed example</h1>")
                        page.locator("#fed-js").fill("")
                        page.get_by_role("button",name="Run preview").click()
                        expect(frame.get_by_text("Changed example",exact=True)).to_be_visible()
                        page.get_by_role("button",name="Reset editor").click()
                        expect(page.locator("#fed-html")).to_have_value(row["example"]["html"])
                    if row["code"] == "J05":
                        frame.get_by_role("button",name="Load courses").click()
                        expect(frame.locator("#status")).to_have_text("Loaded")
                        frame.locator("#fail").check()
                        frame.get_by_role("button",name="Load courses").click()
                        expect(frame.locator("#status")).to_have_text("Unable to load. Try again.")
                    if row["code"] == "J06":
                        frame.get_by_role("button",name="Trace").click()
                        expect(frame.locator("#out")).to_have_text("A sync 1\nB sync 2\nC promise\nD timer\n")
                    if row["code"] == "J07":
                        frame.get_by_role("button",name="Run sample tests").click()
                        expect(frame.locator("#tests li")).to_have_count(4)
                        expect(frame.get_by_text("FAIL:",exact=False)).to_have_count(0)
                    if row["code"] != "W00":
                        expect(page.locator("[data-fed-status]")).not_to_contain_text("Preview error")
            page.set_viewport_size({"width":320,"height":780})
            page.goto(base + "/learn/fed101/",wait_until="domcontentloaded")
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),320)
            outline=page.locator("[data-fed-outline]")
            expect(outline).not_to_have_attribute("open","")
            outline.locator("summary").focus()
            page.keyboard.press("Enter")
            expect(outline).to_have_attribute("open","")
            self.assertEqual(errors,[])
            browser.close()
