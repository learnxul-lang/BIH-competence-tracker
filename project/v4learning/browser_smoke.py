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
            expect(count.locator(".result .metric")).to_have_text("5")
            expect(temp.locator(".result")).to_contain_text("36.72")
            count.locator("input").fill("12")
            expect(count.locator(".result .metric")).to_have_text("12")
            expect(temp.locator(".result")).to_contain_text("36.72")
            count.locator("button").click()
            expect(count.locator(".result .metric")).to_have_text("5")
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),360)
            self.assertFalse(errors,errors)
            browser.close()


    def test_protected_data_runtime_and_plot(self):
        from django.contrib.auth import get_user_model
        from users.models import User_Registration_Table
        from .models import PracticePack
        from .packs import validate_pack
        user=get_user_model().objects.create_user(username="v4-runtime")
        User_Registration_Table.objects.create(user=user,active_status="approved",study_path="DS")
        lesson=catalogue()["lessons"][0]["id"]
        data={"source":"synthetic browser fixture","teaching_blob":catalogue()["blob_sha"],
              "questions":[{"id":"q","lesson":lesson,"prompt":"Test","kind":"exact","answer":"1","explanation":"Test"}],
              "laboratories":[{"id":"l","lesson":lesson,"title":"Add","task":"Return a+b","starter":"def add(a,b): pass","tests":[{"name":"simple","function":"add","args":[2,2],"expected":4}]}]}
        rev=validate_pack(data)
        PracticePack.objects.create(revision=rev,source="fixture",content=data,approved=True)
        self.client.force_login(user)
        with override_settings(BIH_V4_PRACTICE_REVISION=rev),sync_playwright() as p:
            browser=p.chromium.launch(headless=True)
            context=browser.new_context()
            context.add_cookies([{"name":k,"value":m.value,"url":self.live_server_url} for k,m in self.client.cookies.items()])
            page=context.new_page()
            page.goto(self.live_server_url+reverse("v4learning:practice")+"?lab=l")
            page.locator("#v4-code").fill("def add(a,b): return a+b")
            page.locator("[data-python-test]").click()
            expect(page.locator("[data-python-results]")).to_contain_text("1 / 1 passed",timeout=190000)
            page.goto(self.live_server_url+reverse("v4learning:dataset"))
            page.locator("[data-python-run]").click()
            expect(page.locator("[data-python-output]")).to_contain_text("Mean quantity:",timeout=190000)
            page.locator("[data-python-plot]").click()
            expect(page.locator("[data-python-plot-output] img")).to_be_visible(timeout=190000)
            browser.close()

    def test_hybrid_layouts_all_public_controls_and_responsive_design(self):
        import re
        from pathlib import Path
        from learning.v22_source import source_manifest
        manifest = source_manifest()
        static = Path(__file__).resolve().parents[1] / "learning/static/public_learning"
        public_ids = sorted({demo for parts in manifest["parts"].values()
                             for part in parts if "html" in part
                             for demo in re.findall(r'data-v22-demo="([^"]+)"', part["html"])})
        self.assertEqual(len(public_ids), 54)
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 360, "height": 800}, reduced_motion="reduce")
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            # Use the actual public runtime and stylesheet, without loading the protected pack.
            page.route("**/hybrid-test-fixture", lambda route: route.fulfill(status=200, content_type="text/html", body="<html></html>"))
            page.goto(self.live_server_url + "/hybrid-test-fixture")
            page.set_content('<!doctype html><meta name="viewport" content="width=device-width, initial-scale=1">'
                             '<main class="v22-reader" style="max-width:960px;margin:auto;min-width:0">'
                             + "".join(f'<div class="v22-demo" data-v22-demo="{demo}"></div>' for demo in public_ids)
                             + '</main>')
            page.add_style_tag(path=str(static / "v22_source.css"))
            page.add_script_tag(path=str(static / "v22_source.js"))
            self.assertEqual(page.locator('[data-v22-mounted="true"]').count(), 54)
            self.assertEqual(set(page.locator("[data-v22-layout]").evaluate_all(
                "(nodes)=>nodes.map(n=>n.dataset.v22Layout)")), {"split","shelf","dashboard","comparison"})
            self.assertEqual(page.evaluate("ids=>ids.map(id=>BIHV22Source.layoutFor(id))",
                                           manifest["private_demo_ids"]), ["dashboard"] * 6)
            tested = 0
            for demo in public_ids:
                card = page.locator(f'[data-v22-demo="{demo}"]')
                result = card.locator(".result")
                initial = result.inner_text()
                controls = card.locator(".controls input, .controls select")
                for control in controls.all():
                    self.assertTrue(control.evaluate("(n)=>!!n.closest('label')"))
                    kind = control.evaluate("(n)=>n.tagName==='SELECT'?'select':n.type")
                    if kind == "range":
                        control.fill(control.get_attribute("min"))
                        control.fill(control.get_attribute("max"))
                    elif kind == "select":
                        for option in control.locator("option").all():
                            control.select_option(option.get_attribute("value"))
                    else:
                        control.fill("42")
                        control.fill("<script>not markup</script>")
                    tested += 1
                if controls.count():
                    card.get_by_role("button", name="Reset experiment").click()
                    self.assertEqual(result.inner_text(), initial, demo)
                self.assertEqual(result.locator("script").count(), 0)
                self.assertTrue(card.locator(".v22-output-panel").is_visible())
            self.assertGreaterEqual(tested, 80)
            stock = page.locator('[data-v22-demo="stock"]')
            self.assertEqual(stock.locator(".v22-object-picture").count(), 7)
            stock.locator("input").fill("10")
            self.assertEqual(stock.locator(".v22-object-picture").count(), 0)
            expect(stock.locator(".result")).to_contain_text("No items remaining")
            stock.get_by_role("button", name="Reset experiment").click()
            count = page.locator('[data-v22-demo="discrete"]')
            self.assertEqual(count.locator(".v22-object-picture").count(), 5)
            count.locator("input").fill("20")
            self.assertEqual(count.locator(".v22-object-picture").count(), 20)
            temp = page.locator('[data-v22-demo="continuous"]')
            initial_svg = temp.locator(".v22-thermometer").inner_html()
            temp.locator('input[type="range"]').fill("42")
            self.assertNotEqual(temp.locator(".v22-thermometer").inner_html(), initial_svg)
            expect(temp.locator(".result .metric")).to_have_text("42.00 °C")
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 360)
            for width in (768, 1280):
                page.set_viewport_size({"width": width, "height": 900})
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width)
            self.assertEqual(stock.locator(".v22-sim-body").evaluate(
                "(n)=>getComputedStyle(n).gridTemplateColumns.split(' ').length"), 2)
            self.assertFalse(errors, errors)
            browser.close()
