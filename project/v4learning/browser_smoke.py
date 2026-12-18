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
            expect(page.locator(".fv-unit h2")).to_have_text(row["title"])
            count=page.locator('[data-v4-demo="discrete"]')
            temp=page.locator('[data-v4-demo="continuous"]')
            expect(count.locator(".result .metric")).to_have_text("5")
            expect(count.locator("[data-chat-visual] svg")).to_be_visible()
            expect(temp.locator("[data-chat-visual] svg")).to_be_visible()
            expect(count.locator("button")).to_have_text("Reset")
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


    def test_data_format_explorers_mobile_and_static_fallback(self):
        url=self.live_server_url+reverse("public_learning:lesson",
                   args=["understanding-data","structure-sources-and-observations"])
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True)
            page=browser.new_page(viewport={"width":360,"height":800})
            errors=[]
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.goto(url)
            csv=page.locator("[data-format-csv]")
            expect(csv.locator("[data-csv-raw]")).to_have_text("101,Ayanda,Data Science,3")
            csv.get_by_role("button",name="Record 2").click()
            expect(csv.locator('[data-csv-field="1"]')).to_have_text("Sipho")
            expect(csv.locator('[data-csv-field="3"]')).to_have_text("5")
            csv.get_by_role("button",name="Record 3").click()
            expect(csv.locator("[data-csv-raw]")).to_have_text("103,Lerato,Networking,2")
            tree=page.locator("[data-format-tree]")
            tree.locator("summary").filter(has_text="skills").click()
            expect(tree.get_by_text('"Pandas"',exact=True)).to_be_visible()
            tree.locator("summary").filter(has_text="projects").click()
            tree.locator("summary").filter(has_text="Retail Analysis").click()
            expect(tree.get_by_text('"Completed"',exact=True)).to_be_visible()
            converter=page.locator("[data-format-converter]")
            for name in ("json","xml","csv"):
                converter.locator('[data-format-choice="'+name+'"]').click()
                panel=converter.locator('[data-format-panel="'+name+'"]')
                expect(panel).to_be_visible()
                expect(converter.locator("[data-format-panel]:visible")).to_have_count(1)
                expect(converter.locator("[data-format-count]")).to_have_text(str(len(panel.locator("code").text_content())))
            expect(page.locator("[data-format-diagram] svg")).to_have_count(4)
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),360)
            self.assertFalse(errors,errors)
            offline=browser.new_page(java_script_enabled=False,viewport={"width":360,"height":800})
            offline.goto(url)
            expect(offline.locator("[data-format-panel]:visible")).to_have_count(3)
            expect(offline.locator("[data-format-diagram] svg")).to_have_count(4)
            browser.close()


    def test_chat_style_simulation_theme(self):
        url=self.live_server_url+reverse("public_learning:lesson",
                   args=["understanding-data","structure-sources-and-observations"])
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True)
            page=browser.new_page(viewport={"width":1024,"height":800})
            page.goto(url)
            csv=page.locator("[data-format-csv]")
            first=csv.get_by_role("button",name="Record 1")
            second=csv.get_by_role("button",name="Record 2")
            expect(first).to_have_css("background-color","rgb(37, 99, 235)")
            expect(csv.locator("h5").first).to_have_css("color","rgb(23, 35, 59)")
            expect(csv.locator(".df-fields > div").first).to_have_css("background-color","rgb(241, 245, 249)")
            second.hover()
            expect(second).to_have_css("background-color","rgb(241, 245, 249)")
            second.click()
            expect(second).to_have_attribute("aria-pressed","true")
            expect(second).to_have_css("background-color","rgb(37, 99, 235)")
            expect(csv.locator('[data-csv-field="1"]')).to_have_text("Sipho")
            page.set_viewport_size({"width":360,"height":800})
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),360)
            browser.close()
