from urllib.parse import urlsplit

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings
from playwright.sync_api import sync_playwright, expect

HOST = "learn.beaconinnovationhub.co.za"

@override_settings(ALLOWED_HOSTS=[HOST, "localhost", "127.0.0.1"], BIH_PUBLIC_LEARNING_ENABLED=True,
                   BIH_PUBLIC_LEARNING_PREVIEW=True, ENVIRONMENT="test")
class CoursePathwayBrowser(StaticLiveServerTestCase):
    def test_pathway_keyboard_links_and_mobile(self):
        port = urlsplit(self.live_server_url).port
        url = f"http://{HOST}:{port}"
        with sync_playwright() as p:
            browser = p.chromium.launch(args=[f"--host-resolver-rules=MAP {HOST} 127.0.0.1", "--no-proxy-server"])
            context = browser.new_context(viewport={"width":1280,"height":850}, reduced_motion="reduce")
            context.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(url + "/fields/data-science/", wait_until="domcontentloaded")
            page.get_by_role("link", name="Open course").click()
            expect(page.locator("[data-pc-lesson-heading] h1")).to_have_text("Common Data Foundations")
            self.assertTrue(page.url.endswith("/learn/common-data-foundations/"))
            page.set_viewport_size({"width":360,"height":800})
            contents = page.get_by_role("button", name="Course contents", exact=True)
            contents.click()
            menu = page.get_by_role("dialog", name="Course contents")
            expect(menu.locator("[data-course-module]")).to_have_count(13)
            second = menu.locator('[data-course-module="01"]')
            second.locator("summary").focus()
            page.keyboard.press("Enter")
            expect(second).to_have_attribute("open", "")
            link = second.get_by_role("link").first
            href = link.get_attribute("href")
            link.click()
            self.assertTrue(page.url.endswith(href), page.url)
            expect(page.locator("body")).to_have_class("bih-classroom-page public-classroom-v13")
            contents = page.get_by_role("button", name="Course contents", exact=True)
            expect(contents).to_be_visible()
            expect(page.locator(".pc-icon-header")).to_have_count(1)
            expect(page.locator("[data-pc-lesson-heading] h1")).to_be_visible()
            expect(page.locator("[data-pc-lesson-heading]")).to_have_count(1)
            expect(page.locator(".site-public-header")).to_have_count(0)
            contents.click()
            menu = page.get_by_role("dialog", name="Course contents")
            expect(menu).to_be_visible()
            expect(menu.locator("[data-course-module]")).to_have_count(13)
            page.keyboard.press("Escape")
            expect(menu).not_to_be_visible()
            expect(contents).to_be_focused()
            account = page.get_by_label("Account menu")
            account.click()
            expect(page.get_by_role("link", name="Register", exact=True)).to_be_visible()
            page.keyboard.press("Escape")
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),360)
            focus = page.locator("[data-pc-focus]")
            focus.click()
            expect(focus).to_have_attribute("aria-pressed", "true")
            page.keyboard.press("Escape")
            expect(focus).to_have_attribute("aria-pressed", "false")
            settings = page.get_by_role("button", name="Reading preferences")
            settings.click()
            panel = page.get_by_role("dialog", name="Reading preferences")
            expect(panel).to_be_visible()
            expect(panel.locator(".rp-advanced[open]")).to_have_count(0)
            panel.get_by_role("radio", name="Dark").check()
            panel.locator("#rp-size").fill("22")
            expect(page.locator("body")).to_have_attribute("data-rp-theme", "dark")
            expect(page.locator("body")).to_have_attribute("data-rp-size", "22")
            self.assertLessEqual(panel.evaluate("(el) => el.scrollWidth - el.clientWidth"), 1)
            self.assertGreaterEqual(panel.evaluate("""el => {
                const rgb=c=>c.match(/\\d+/g).slice(0,3).map(Number).map(x=>{x/=255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4});
                const lum=c=>rgb(c).reduce((s,x,i)=>s+x*[.2126,.7152,.0722][i],0);
                const style=getComputedStyle(el),a=lum(style.color),b=lum(style.backgroundColor);
                return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
            }"""),4.5)
            panel.get_by_role("button", name="Done").click()
            expect(panel).not_to_be_visible()
            expect(settings).to_be_focused()
            page.reload(wait_until="domcontentloaded")
            expect(page.locator("body")).to_have_attribute("data-rp-theme", "dark")
            expect(page.locator("body")).to_have_attribute("data-rp-size", "22")
            settings.click()
            panel.locator("#rp-preset").select_option("focus")
            expect(focus).to_have_attribute("aria-pressed", "true")
            panel.get_by_role("button", name="Done").click()
            page.reload(wait_until="domcontentloaded")
            expect(focus).to_have_attribute("aria-pressed", "true")
            settings.click()
            panel.locator("#rp-preset").select_option("lite")
            expect(page.locator("body")).to_have_attribute("data-rp-lite", "true")
            expect(page.locator("body")).to_have_attribute("data-rp-motion", "true")
            panel.get_by_role("button", name="Restore defaults").click()
            expect(page.locator("body")).to_have_attribute("data-rp-theme", "light")
            expect(page.locator("body")).to_have_attribute("data-rp-size", "17")
            page.keyboard.press("Escape")
            expect(panel).not_to_be_visible()
            expect(settings).to_be_focused()
            for width in (320, 360, 1280):
                page.set_viewport_size({"width":width,"height":800})
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),width)
            self.assertFalse(errors, errors)
            offline = browser.new_context(java_script_enabled=False, viewport={"width":360,"height":800})
            offline.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            static = offline.new_page()
            static.goto(url + "/courses/common-data-foundations/", wait_until="domcontentloaded")
            self.assertTrue(static.url.endswith("/learn/common-data-foundations/"))
            static.locator('[data-course-module="07"] summary').click()
            expect(static.locator('[data-course-module="07"]')).to_have_attribute("open", "")
            expect(static.locator('[data-course-module="07"]').get_by_role("link").first).to_be_visible()
            self.assertLessEqual(static.evaluate("document.documentElement.scrollWidth"),360)
            browser.close()
