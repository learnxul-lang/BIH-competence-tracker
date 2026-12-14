from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings
from django.urls import reverse
from playwright.sync_api import sync_playwright, expect
from learning.public_learning import catalogue


@override_settings(BIH_PUBLIC_LEARNING_ENABLED=True,BIH_PUBLIC_LEARNING_PREVIEW=True,ENVIRONMENT="test",
                   BIH_V4_ANALYTICS_ENABLED=False)
class V4BrowserSmoke(StaticLiveServerTestCase):
    def test_public_mobile_and_independent_controls(self):
        row=catalogue()["lessons"][1]
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True)
            page=browser.new_page(viewport={"width":360,"height":800})
            errors=[]
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.goto(self.live_server_url+reverse("public_learning:lesson",args=[row["module"],row["slug"]]))
            expect(page.locator("h1")).to_have_text(row["title"])
            count=page.locator('[data-v4-demo="discrete"]')
            temp=page.locator('[data-v4-demo="continuous"]')
            expect(count.locator("output")).to_contain_text("Whole items: 5")
            expect(temp.locator("output")).to_contain_text("26.75")
            count.locator("input").fill("12")
            expect(count.locator("output")).to_contain_text("Whole items: 12")
            expect(temp.locator("output")).to_contain_text("26.75")
            count.locator("button").click()
            expect(count.locator("output")).to_contain_text("Whole items: 5")
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),360)
            self.assertFalse(errors,errors)
            browser.close()
