from urllib.parse import urlsplit

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings
from playwright.sync_api import sync_playwright, expect

HOST = "learn.beaconinnovationhub.co.za"

@override_settings(ALLOWED_HOSTS=[HOST, "localhost", "127.0.0.1"], BIH_PUBLIC_LEARNING_ENABLED=True)
class LearningLibraryBrowser(StaticLiveServerTestCase):
    def test_library_navigation_search_filters_and_mobile_drawer(self):
        port = urlsplit(self.live_server_url).port
        url = f"http://{HOST}:{port}"
        with sync_playwright() as p:
            browser = p.chromium.launch(args=[f"--host-resolver-rules=MAP {HOST} 127.0.0.1", "--no-proxy-server"])
            context = browser.new_context(viewport={"width":1280,"height":850}, reduced_motion="reduce")
            context.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(url + "/", wait_until="domcontentloaded")
            page.get_by_role("link", name="Explore Data Science courses").click()
            expect(page.get_by_role("heading", name="Data Science", exact=True)).to_be_visible()
            expect(page.locator("[data-course-card]")).to_have_count(1)
            expect(page.locator(".cl-field-nav [aria-current=page]")).to_have_text("Data Science")
            page.get_by_role("searchbox").fill("SQL")
            page.get_by_role("button", name="Search", exact=True).click()
            expect(page.locator("[data-course-card]")).to_have_count(1)
            page.get_by_role("button", name="Specialisation").click()
            expect(page.get_by_text("No matching courses")).to_be_visible()
            page.get_by_role("link", name="Clear filters").click()
            expect(page.get_by_role("link", name="Open course")).to_have_attribute("href", "/courses/common-data-foundations/")
            expect(page.get_by_role("link", name="Enter classroom")).to_have_attribute("href", "/learn/common-data-foundations/")
            page.set_viewport_size({"width":360,"height":800})
            drawer = page.locator("[data-field-drawer]")
            expect(drawer).not_to_have_attribute("open", "")
            drawer.locator("summary").click()
            expect(drawer).to_have_attribute("open", "")
            drawer.get_by_role("link", name="Cybersecurity").click()
            expect(page.get_by_text("No public courses published yet")).to_be_visible()
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),360)
            self.assertFalse(errors,errors)
            offline = browser.new_context(java_script_enabled=False, viewport={"width":360,"height":800})
            offline.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            static = offline.new_page()
            static.goto(url + "/fields/data-analytics/", wait_until="domcontentloaded")
            expect(static.get_by_role("link", name="Open course")).to_be_visible()
            static.get_by_role("searchbox").fill("unavailable")
            static.get_by_role("button", name="Search", exact=True).click()
            expect(static.get_by_text("No matching courses")).to_be_visible()
            self.assertLessEqual(static.evaluate("document.documentElement.scrollWidth"),360)
            browser.close()
