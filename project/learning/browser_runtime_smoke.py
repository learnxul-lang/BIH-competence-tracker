"""Opt-in real Chromium smoke test. Synthetic accounts only; no production URLs."""
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.contrib.auth.models import User
from django.urls import reverse
from users.models import User_Registration_Table
from playwright.sync_api import sync_playwright, expect

class BrowserRuntimeSmoke(StaticLiveServerTestCase):
    def test_browser_runtimes(self):
        user = User.objects.create_user(username="runtime-smoke")
        User_Registration_Table.objects.create(user=user, active_status="approved", study_path="FRT_DEV")
        self.client.force_login(user)
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context()
            context.add_cookies([{"name": k,"value":m.value,"url":self.live_server_url} for k,m in self.client.cookies.items()])
            errors = []
            cases = [
                ("javascript","data-eng-run","5"),
                ("javascript","data-eng-test","2 / 2 passed"),
                ("typescript","data-eng-test","2 / 2 passed"),
                ("html","data-eng-test","4 / 4 passed"),
                ("css","data-eng-run","Static preview"),
                ("json","data-eng-run","Valid JSON"),
                ("yaml","data-eng-run","Valid YAML"),
                ("network","data-eng-run","Hops: 2"),
                ("sql","data-eng-run","Cleo"),
                ("sql","data-eng-test","1 / 1 passed"),
                ("python","data-python-run","20.0"),
                ("python","data-python-test","3 / 3 passed"),
            ]
            for lang, action, expected in cases:
                page = context.new_page()
                page.set_default_timeout(15000)
                page.on("console", lambda msg: print("BROWSER CONSOLE:", msg.text[:400], flush=True) if msg.type=="error" else None)
                page.on("pageerror", lambda error: print("PAGE ERROR:", str(error)[:400], flush=True))
                try:
                    if lang=="python":
                        page.goto(self.live_server_url+reverse("learning:python_studio"))
                        panel=page.locator("[data-python-studio]")
                        if not panel.evaluate("(element) => element.open"):
                            panel.locator(":scope > summary").click()
                    else:
                        page.goto(self.live_server_url+reverse("learning:engineering_studio")+"?language="+lang)
                        panel=page.locator("[data-eng-studio]")
                    panel.locator("["+action+"]").click(timeout=10000)
                    target = panel.locator("[data-python-results]" if action=="data-python-test" else "[data-python-output]") if lang=="python" else panel.locator("[data-eng-results]" if action=="data-eng-test" or lang=="sql" else "[data-eng-output]")
                    expect(target).to_contain_text(expected,timeout=190000 if lang in ("python","sql") else 35000)
                    if lang in ("html","css"):
                        expect(page.frame_locator("[data-eng-frame-slot] iframe").locator("h1")).to_be_visible()
                    print("RUNTIME PASS:",lang,action,expected,flush=True)
                except Exception as exc:
                    output=page.locator("body").inner_text(timeout=3000)[:1500]
                    errors.append(f"{lang} {action}: {str(exc)[:300]} | {output}")
                    print("RUNTIME FAIL:",errors[-1],flush=True)
                finally:
                    page.close()
            browser.close()
            self.assertFalse(errors,"\n".join(errors))
