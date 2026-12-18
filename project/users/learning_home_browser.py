import re
from urllib.parse import urlsplit

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings
from playwright.sync_api import sync_playwright, expect

HOST = "learn.beaconinnovationhub.co.za"

@override_settings(ALLOWED_HOSTS=[HOST, "localhost", "127.0.0.1"],
                   BIH_PUBLIC_LEARNING_ENABLED=True)
class LearningHomeBrowser(StaticLiveServerTestCase):
    def test_logo_motion_navigation_and_responsive_fallback(self):
        port = urlsplit(self.live_server_url).port
        url = f"http://{HOST}:{port}/"
        with sync_playwright() as p:
            browser = p.chromium.launch(args=[f"--host-resolver-rules=MAP {HOST} 127.0.0.1", "--no-proxy-server"])
            context = browser.new_context(viewport={"width": 1280, "height": 850})
            context.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            errors = []
            page = context.new_page()
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.goto(url, wait_until="domcontentloaded")
            hero = page.locator("[data-living-circuit]")
            expect(hero).to_have_class(re.compile(r"\bbl-animated\b"))
            expect(page.locator(".bl-logo")).to_be_visible()
            expect(page.locator(".bl-logo-outline path")).to_have_count(2)
            toggle = page.locator("[data-circuit-toggle]")
            toggle.click()
            expect(toggle).to_have_text("Resume animation")
            expect(page.locator(".bl-logo")).to_have_css("opacity", "1")
            page.reload(wait_until="domcontentloaded")
            expect(toggle).to_have_text("Resume animation")
            toggle.click()
            expect(toggle).to_have_text("Pause animation")
            page.set_viewport_size({"width": 360, "height": 800})
            page.get_by_role("link", name="Explore learning").click()
            expect(page.locator("#fields")).to_be_visible()
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 360)
            expect(page.locator("[data-learning-field]")).to_have_count(10)
            expect(page.get_by_role("link", name="Explore Data Analytics courses")).to_have_attribute("href", "/fields/data-analytics/")
            header = page.locator("[data-learning-navigation]")
            expect(header).to_be_visible()
            expect(header.locator(".bl-icon-links a")).to_have_count(4)
            account = header.get_by_label("Account menu")
            account.click()
            expect(header.get_by_role("link", name="Sign in", exact=True)).to_be_visible()
            page.keyboard.press("Escape")
            expect(account).to_be_focused()
            account.click()
            header.get_by_role("link", name="Sign in", exact=True).click()
            expect(page.locator("[data-learning-navigation]")).to_be_visible()
            expect(page).to_have_title("Sign in | BIH Learning")
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),360)
            page.goto(url + "register/", wait_until="domcontentloaded")
            expect(page).to_have_title("Create account | BIH Learning")
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),360)
            page.goto(url, wait_until="domcontentloaded")
            page.emulate_media(reduced_motion="reduce")
            expect(toggle).to_be_hidden()
            expect(page.locator(".bl-logo")).to_have_css("opacity", "1")
            self.assertFalse(errors, errors)
            offline = browser.new_context(java_script_enabled=False, viewport={"width": 360, "height": 800})
            offline.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            static = offline.new_page()
            static.goto(url, wait_until="domcontentloaded")
            expect(static.locator(".bl-logo")).to_be_visible()
            expect(static.get_by_role("link", name="Explore learning")).to_be_visible()
            self.assertLessEqual(static.evaluate("document.documentElement.scrollWidth"), 360)
            browser.close()
