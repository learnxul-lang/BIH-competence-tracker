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

class ProfessionalVisualBrowserSmoke(StaticLiveServerTestCase):
    def test_approved_professional_visuals(self):
        import re
        from .df_professional import KEYS, sections
        user = User.objects.create_superuser(username="professional-visual-smoke")
        self.client.force_login(user)
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 390, "height": 844})
            context.add_cookies([{"name": k, "value": m.value, "url": self.live_server_url}
                                 for k, m in self.client.cookies.items()])
            page = context.new_page()
            page.set_default_timeout(15000)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            total = 0
            for key in KEYS:
                source = sections("df_original.md")[key] + sections("df_visual_extension.md")[key]
                ids = re.findall(r"\[\[visual:([a-z0-9-]+)\]\]", source)
                page.goto(self.live_server_url + reverse("learning:df_professional", args=[key]))
                expect(page.locator("[data-df-visual]")).to_have_count(len(ids))
                for visual in ids:
                    panel = page.locator('[data-df-visual="' + visual + '"]')
                    expect(panel.locator(".df-prof-card")).to_have_count(1)
                    expect(panel).not_to_contain_text("This teaching visual could not be rendered.")
                self.assertFalse(page.locator("article.academic-note").evaluate(
                    "(el) => el.scrollWidth > el.clientWidth + 3"), key)
                total += len(ids)
            self.assertEqual(total, 58)
            page.goto(self.live_server_url + reverse("learning:df_professional", args=["df001"]))
            sql = page.locator('[data-df-visual="sql"]')
            sql.get_by_role("button", name="WHERE", exact=True).click()
            expect(sql).to_contain_text("3 rows returned")
            sql.locator('input[data-field="mark"]').fill("90")
            expect(sql).to_contain_text("1 rows returned")
            sql.get_by_role("button", name="AVG", exact=True).click()
            expect(sql).to_contain_text("68.80%")
            page.goto(self.live_server_url + reverse("learning:df_professional", args=["df004"]))
            cleaning = page.locator('[data-df-visual="cleaning"]')
            for field in cleaning.locator('input[type="checkbox"]').all():
                field.check()
            expect(cleaning).to_contain_text("Initial cleaning complete")
            cleaning.get_by_role("button", name="Reset simulation").click()
            expect(cleaning).to_contain_text("Missing")
            page.goto(self.live_server_url + reverse("learning:df_professional", args=["df005"]))
            normal = page.locator('[data-df-visual="normal"]')
            normal.get_by_role("button", name="±2σ").click()
            expect(normal).to_contain_text("95.45%")
            normal.locator('input[data-field="sd"]').fill("15")
            expect(normal).to_contain_text("30 to 90")
            sample = page.locator('[data-df-visual="sample-size"]')
            sample.locator('input[data-field="n"]').fill("100")
            expect(sample).to_contain_text("1.20 min")
            z = page.locator('[data-df-visual="zscore"]')
            z.locator('input[data-field="mark"]').fill("65")
            expect(z).to_contain_text("0.00")
            hypothesis = page.locator('[data-df-visual="hypothesis"]')
            expect(hypothesis).to_contain_text("Reject the null hypothesis")
            hypothesis.locator('input[data-field="mean"]').fill("100")
            expect(hypothesis).to_contain_text("Fail to reject the null hypothesis")
            page.goto(self.live_server_url + reverse("learning:df_professional", args=["df006"]))
            pipeline = page.locator('[data-df-visual="pipeline"]')
            for label in ("Extract data", "Transform data", "Load data"):
                pipeline.get_by_role("button", name=label, exact=True).click()
            expect(pipeline).to_contain_text("960 validated records stored")
            page.goto(self.live_server_url + reverse("learning:df_professional", args=["df010"]))
            quiz = page.locator('[data-df-visual="quiz"]')
            for idx, answer in enumerate((1, 2, 0, 3, 1)):
                quiz.locator('input[type="radio"]').nth(answer).check()
                quiz.get_by_role("button", name="Submit assessment" if idx == 4 else "Next question").click()
            expect(quiz).to_contain_text("5 out of 5 correct")
            self.assertFalse(errors, "\\n".join(errors))
            browser.close()


class UnifiedCourseNavigationBrowserSmoke(StaticLiveServerTestCase):
    def test_unified_outline_across_views_and_mobile(self):
        user = User.objects.create_superuser(username="unified-navigation-smoke")
        self.client.force_login(user)
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 390, "height": 844})
            context.add_cookies([{"name": k, "value": m.value, "url": self.live_server_url}
                                 for k, m in self.client.cookies.items()])
            page = context.new_page()
            expected = [f"{n:02}" for n in range(12)] + ["capstone"]
            paths = (
                reverse("learning:content_list"),
                reverse("learning:foundation_v3", args=["lab-01"]) + "?stage=learn",
                reverse("learning:df_professional", args=["df005"]),
            )
            mapping = {"04": ["df004"], "06": ["df002", "df003"],
                       "07": ["df001"], "08": ["df005"],
                       "09": ["df006", "df008"], "10": ["df007", "df009"],
                       "11": ["df010"]}
            for path in paths:
                page.goto(self.live_server_url + path)
                outline = page.locator("[data-course-module]")
                expect(outline).to_have_count(13)
                self.assertEqual(outline.evaluate_all(
                    "(els) => els.map(el => el.dataset.courseModule)"), expected)
                menu = outline.first.locator("..")
                if not menu.evaluate("(el) => el.open"):
                    menu.locator(":scope > summary").click()
                for module, keys in mapping.items():
                    group = page.locator('[data-course-module="' + module + '"]')
                    if not group.evaluate("(el) => el.open"):
                        group.locator(":scope > summary").click()
                    for key in keys:
                        link = group.locator('a[href="' + reverse("learning:df_professional", args=[key]) + '"]')
                        expect(link).to_be_visible()
                expect(outline.last.locator("summary")).to_contain_text("Final Capstone Assessment")
                expect(page.get_by_text("Professional Data Competency Extension", exact=True)).to_have_count(0)
            page.locator('[data-course-module="11"] a[href="' +
                         reverse("learning:df_professional", args=["df010"]) + '"]').click()
            expect(page.locator("article.academic-note [data-df-visual]").first).to_be_visible()
            expect(page.locator('a[aria-current="page"]').filter(has_text="DF010")).to_have_count(1)
            browser.close()


class ProfessionalLaboratoryBrowserSmoke(StaticLiveServerTestCase):
    def test_statistics_laboratory_runtime_and_saved_work(self):
        import json
        from pathlib import Path
        user = User.objects.create_superuser(username="professional-lab-browser")
        self.client.force_login(user)
        references = json.loads((Path(__file__).with_name("professional_content") /
                                 "formative_reference.json").read_text())
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width":390,"height":844})
            context.add_cookies([{"name": k, "value": m.value, "url":self.live_server_url}
                                 for k,m in self.client.cookies.items()])
            page = context.new_page()
            page.goto(self.live_server_url + reverse("learning:df_professional", args=["df005"]))
            page.get_by_role("link", name="Open practical laboratories (15) →").click()
            expect(page.locator(".df-lab-row")).to_have_count(15)
            page.locator(".df-lab-row").first.click()
            expect(page.locator("[data-df-laboratory]")).to_have_attribute("data-df-laboratory","df005-l01")
            page.locator("#df-lab-code").fill(references["df005-l01"])
            studio = page.locator("[data-python-studio]")
            studio.locator("[data-python-test]").click()
            expect(studio.locator("[data-python-results]")).to_contain_text("2 / 2 passed", timeout=190000)
            page.locator("#df-lab-reflection").fill("Known population standard deviation; independent observations.")
            page.get_by_role("button",name="Save draft").click()
            expect(page.get_by_role("status").filter(has_text="Draft saved")).to_be_visible()
            expect(page.locator("#df-lab-code")).to_have_value(references["df005-l01"])
            page.get_by_role("button",name="Mark self-complete").click()
            expect(page.get_by_text("Self-completed — not an assessed grade.")).to_be_visible()
            expect(page.locator("progress")).to_have_attribute("value","1")
            browser.close()


class CourseNavigationTypographySmoke(StaticLiveServerTestCase):
    def test_course_navigation_layout_on_desktop_and_mobile(self):
        user = User.objects.create_superuser(username="course-typography-smoke")
        self.client.force_login(user)
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            for width in (390, 1280):
                context = browser.new_context(viewport={"width": width, "height": 900})
                context.add_cookies([{"name": k, "value": m.value, "url": self.live_server_url}
                                     for k, m in self.client.cookies.items()])
                page = context.new_page()
                paths = (reverse("learning:content_list"),
                         reverse("learning:foundation_v3", args=["lab-01"]) + "?stage=learn",
                         reverse("learning:df_professional", args=["df005"]))
                for path in paths:
                    page.goto(self.live_server_url + path)
                    modules = page.locator("[data-course-module]")
                    expect(modules).to_have_count(13)
                    menu = modules.first.locator("..")
                    if not menu.evaluate("(el) => el.open"):
                        menu.locator(":scope > summary").click()
                    for row in modules.all():
                        summary = row.locator(":scope > summary")
                        expect(summary).to_be_visible()
                        self.assertEqual(summary.evaluate("(el) => getComputedStyle(el).display"), "grid")
                        meta = summary.locator(".course-nav-meta")
                        self.assertEqual(meta.evaluate("(el) => getComputedStyle(el).float"), "none")
                        self.assertTrue(summary.evaluate("""el => {
                            const label = el.querySelector('.course-nav-label');
                            const title = el.querySelector('.course-nav-title');
                            const meta = el.querySelector('.course-nav-meta');
                            const a = title.getBoundingClientRect(), b = meta.getBoundingClientRect();
                            return label.scrollWidth <= label.clientWidth + 2 &&
                                   b.top >= a.bottom - 1 && el.scrollWidth <= el.clientWidth + 2;
                        }"""), path)
                    expect(modules.last.locator(".course-nav-title")).to_have_text("Final Capstone Assessment")
                    stats = page.locator('[data-course-module="08"]')
                    if not stats.evaluate("(el) => el.open"):
                        stats.locator(":scope > summary").click()
                    expect(stats.get_by_role("link", name="DF005 — Inferential statistics laboratories")).to_be_visible()
                context.close()
            browser.close()


class FoundationTopicCorrespondenceBrowserSmoke(StaticLiveServerTestCase):
    def test_introductory_topic_and_assessed_lesson_correspondence(self):
        from django.test import override_settings
        user = User.objects.create_superuser(username="topic-correspondence-smoke")
        self.client.force_login(user)
        with override_settings(BIH_PUBLIC_LEARNING_ENABLED=True, BIH_PUBLIC_LEARNING_PREVIEW=True, ENVIRONMENT="test"):
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(viewport={"width":390,"height":844})
                context.add_cookies([{"name": k, "value": m.value, "url": self.live_server_url}
                                     for k,m in self.client.cookies.items()])
                page = context.new_page()
                page.goto(self.live_server_url + reverse("learning:foundation_v3", args=["lab-01"]) + "?stage=learn")
                expect(page.locator(".fv-unit h2")).to_have_text("Variables and data types")
                expect(page.locator("[data-v4-lesson]:not([data-v4-lesson^=depth-])")).to_have_count(1)
                expect(page.locator("[data-v4-lesson]:not([data-v4-lesson^=depth-])")).to_have_attribute("data-v4-lesson", "v4-01-variables-and-types")
                expect(page.locator('[data-v4-lesson="depth-lab-01"]')).to_have_count(1)
                menu = page.locator("[data-fv-contents]")
                if not menu.evaluate("(el) => el.open"):
                    menu.locator(":scope > summary").click()
                module = page.locator('[data-course-module="00"]')
                if not module.evaluate("(el) => el.open"):
                    module.locator(":scope > summary").click()
                module.locator('a[href="' + reverse("learning:foundation_topic", args=["v4-00-data-and-information"]) + '"]').click()
                expect(page.locator(".fv-unit h2")).to_have_text("Data and information")
                expect(page.locator("[data-v4-lesson]:not([data-v4-lesson^=depth-])")).to_have_count(1)
                expect(page.locator("[data-v4-lesson]:not([data-v4-lesson^=depth-])")).to_have_attribute("data-v4-lesson", "v4-00-data-and-information")
                expect(page.locator('button[value="learn"]')).to_have_count(0)
                browser.close()


class SQLMasteryBrowserSmoke(StaticLiveServerTestCase):
    def test_sql_visuals_and_runtime(self):
        from .sql_mastery import lessons, lab_catalogue
        user=User.objects.create_superuser(username="sql-mastery-browser")
        self.client.force_login(user)
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True)
            context=browser.new_context(viewport={"width":390,"height":844})
            context.add_cookies([{"name":k,"value":m.value,"url":self.live_server_url} for k,m in self.client.cookies.items()])
            page=context.new_page()
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            for item in lessons():
                page.goto(self.live_server_url+reverse("learning:sql_lesson",args=[item["id"]]))
                expect(page.locator("[data-sql-visual]")).to_have_count(len(item["visuals"]))
                for visual in page.locator("[data-sql-visual]").all():
                    expect(visual.locator(".sql-result")).not_to_be_empty()
                    choices=visual.locator("select")
                    if choices.count() and choices.first.locator("option").count()>1:
                        choices.first.select_option(index=1)
                        expect(visual.locator(".sql-result")).not_to_be_empty()
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),400)
            page.goto(self.live_server_url+reverse("learning:sql_lesson",args=["sql-05"]))
            page.locator("[data-sql-seed]").click()
            page.locator("[data-eng-run]").click()
            expect(page.locator("[data-eng-schema]")).to_contain_text("products",timeout=190000)
            page.locator("#sql-code").fill("SELECT product_name FROM products WHERE product_id=101;")
            page.locator("[data-eng-run]").click()
            expect(page.locator("[data-eng-results]")).to_contain_text("Laptop",timeout=190000)
            page.goto(self.live_server_url+reverse("learning:sql_lab",args=["sql-l08"]))
            lab=next(r for r in lab_catalogue()[1] if r["id"]=="sql-l08")
            page.locator("#sql-code").fill(lab["reference"])
            page.locator("[data-eng-test]").click()
            expect(page.locator("[data-eng-results]")).to_contain_text("1 / 1 passed",timeout=190000)
            self.assertEqual(errors,[])
            browser.close()


class SQLAlignmentBrowserSmoke(StaticLiveServerTestCase):
    def test_warehouse_and_bound_parameters(self):
        from .sql_mastery import alignment_catalogue
        user=User.objects.create_superuser(username="sql-alignment-browser")
        self.client.force_login(user)
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True)
            context=browser.new_context(viewport={"width":390,"height":844})
            context.add_cookies([{"name":k,"value":m.value,"url":self.live_server_url} for k,m in self.client.cookies.items()])
            page=context.new_page()
            page.goto(self.live_server_url+reverse("learning:sql_lesson",args=["sql-03"]))
            page.locator("[data-sql-warehouse]").click()
            page.locator("[data-eng-run]").click()
            expect(page.locator("[data-eng-schema]")).to_contain_text("dw_fact_sales",timeout=190000)
            page.locator("#sql-code").fill("SELECT SUM(quantity*unit_price_cents) FROM dw_fact_sales;")
            page.locator("[data-eng-run]").click()
            expect(page.locator("[data-eng-results]")).to_contain_text("174000",timeout=190000)
            lab=next(r for r in alignment_catalogue()[1] if r["id"]=="sql-l22")
            page.goto(self.live_server_url+reverse("learning:sql_lab",args=[lab["id"]]))
            page.locator("#sql-code").fill(lab["reference"])
            page.locator("[data-python-test]").click()
            expect(page.locator("[data-python-results]")).to_contain_text("3 / 3 passed",timeout=190000)
            browser.close()


class CDFQualityBrowserSmoke(StaticLiveServerTestCase):
    def test_fresh_runtime_dependency_discovery_and_quality_controls(self):
        import json
        from pathlib import Path
        refs=json.loads((Path(__file__).with_name("professional_content")/"formative_reference.json").read_text())
        user=User.objects.create_superuser(username="cdf-quality-browser")
        self.client.force_login(user)
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True)
            context=browser.new_context(viewport={"width":390,"height":844})
            context.add_cookies([{"name":k,"value":m.value,"url":self.live_server_url} for k,m in self.client.cookies.items()])
            page=context.new_page()
            for key,lab in (("df001","df001-l01"),("df001","df001-l03"),("df004","df004-l02"),("df006","df006-l03")):
                page.goto(self.live_server_url+reverse("learning:df_laboratory",args=[key,lab]))
                page.locator("#df-lab-code").fill(refs[lab])
                page.locator("[data-python-test]").click()
                expect(page.locator("[data-python-results]")).to_contain_text("2 / 2 passed",timeout=190000)
            page.goto(self.live_server_url+reverse("learning:foundation_v3",args=["lab-09"])+"?stage=lab")
            page.locator("[data-lab-tab=editor]").click()
            expect(page.locator("#foundation-code")).to_be_visible()
            page.locator("#foundation-code").fill("def array_shape(rows):\n    import numpy as np\n    return list(np.array(rows).shape)")
            page.locator("[data-python-test]").click()
            expect(page.locator("[data-python-results]")).to_contain_text("3 / 3 passed",timeout=190000)
            page.goto(self.live_server_url+reverse("learning:sql_lesson",args=["sql-01"]))
            page.locator("[data-sql-seed]").click()
            page.locator("[data-eng-run]").click()
            expect(page.locator("[data-eng-schema]")).to_contain_text("warehouses",timeout=190000)
            inventory=page.locator("[data-sql-visual]").filter(has=page.get_by_role("heading",name="Inventory transaction",exact=True))
            inventory.get_by_role("button",name="Load query into SQL Studio").click()
            page.locator("[data-eng-run]").click()
            expect(page.locator("[data-eng-results]")).to_contain_text("14",timeout=190000)
            page.goto(self.live_server_url+reverse("learning:df_professional",args=["df005"]))
            hist=page.locator('[data-df-visual="histogram"] svg rect')
            expect(hist).to_have_count(5)
            self.assertEqual(hist.first.get_attribute("x"),"42")
            self.assertAlmostEqual(float(hist.last.get_attribute("x"))+float(hist.last.get_attribute("width")),327)
            expect(page.locator('[data-df-visual="variance"]')).to_contain_text("Population SD")
            page.goto(self.live_server_url+reverse("learning:df_laboratory",args=["df007","df007-l02"]))
            page.locator("[data-cdf-category]").select_option("tea")
            expect(page.locator("[data-cdf-revenue]")).to_have_text("35")
            expect(page.locator("[data-cdf-count]")).to_have_text("2")
            expect(page.locator("[data-cdf-chart] progress").last).to_have_attribute("value","30")
            page.goto(self.live_server_url+reverse("learning:cdf_review")+"?mock=1")
            page.locator("[data-cdf-start]").click()
            expect(page.locator("[data-cdf-clock]")).to_contain_text("Time remaining")
            page.locator("[data-cdf-mock-work] textarea").fill("My practice answer")
            page.get_by_role("button",name="Next",exact=True).click()
            page.get_by_role("button",name="Previous",exact=True).click()
            expect(page.locator("[data-cdf-mock-work] textarea")).to_have_value("My practice answer")
            page.once("dialog",lambda dialog:dialog.accept())
            page.get_by_role("button",name="Finish and review").click()
            expect(page.get_by_text("Model answer",exact=True)).to_be_visible()
            page.get_by_label("My answer meets the model answer").check()
            expect(page.get_by_text("Self-reviewed score: 1 / 80",exact=False)).to_be_visible()
            browser.close()


class LaboratoryTypographyBrowserSmoke(StaticLiveServerTestCase):
    def test_lab_cards_and_labels_follow_readable_layout(self):
        user = User.objects.create_superuser(username="lab-typography-smoke")
        self.client.force_login(user)
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            for width in (360,390,768,1024,1280,1366,1440,1920):
                context = browser.new_context(viewport={"width":width,"height":900})
                context.add_cookies([{"name":k,"value":m.value,"url":self.live_server_url} for k,m in self.client.cookies.items()])
                page = context.new_page()
                for key in ("lab-01","lab-09","capstone"):
                    page.goto(self.live_server_url + reverse("learning:foundation_v3",args=[key]) + "?stage=lab")
                    lab = page.locator(".adaptive-lab")
                    task = lab.locator(".lab-task")
                    expect(task).to_be_visible()
                    self.assertEqual(task.evaluate("el => getComputedStyle(el).display"),"block",(width,key))
                    self.assertTrue(task.evaluate("""el => {
                        const heading=el.querySelector('h4').getBoundingClientRect();
                        const text=el.querySelector('.lab-task-text,.capstone-requirements').getBoundingClientRect();
                        const style=getComputedStyle(el);
                        return text.top>=heading.bottom-1 && Math.abs(heading.left-text.left)<=2 &&
                            text.width>=el.clientWidth-parseFloat(style.paddingLeft)-parseFloat(style.paddingRight)-8 &&
                            el.scrollWidth<=el.clientWidth+2;
                    }"""),(width,key,"task text must occupy the whole card"))
                    if width<=1100:
                        lab.locator("[data-lab-tab=editor]").click()
                    editor=lab.locator(".lab-editor")
                    expect(editor).to_be_visible()
                    self.assertEqual(editor.evaluate("el => getComputedStyle(el).display"),"block")
                    self.assertTrue(editor.evaluate("""el => {
                        const shell=el.querySelector('.lab-editor-shell').getBoundingClientRect();
                        const heading=el.querySelector('.lab-editor-heading').getBoundingClientRect();
                        const help=el.querySelector('.lab-help').getBoundingClientRect();
                        const style=getComputedStyle(el);
                        const available=el.clientWidth-parseFloat(style.paddingLeft)-parseFloat(style.paddingRight);
                        return shell.width>=available-2 && shell.top>=heading.bottom-1 &&
                               help.top>=shell.bottom-1 && el.scrollWidth<=el.clientWidth+2;
                    }"""),(width,key,"editor and help must occupy separate full-width rows"))
                    if key!="capstone":
                        studio=lab.locator(".lab-runtime .python-studio")
                        expect(studio).to_be_visible()
                        self.assertTrue(studio.evaluate("""el => {
                            const title=el.querySelector('summary strong').getBoundingClientRect();
                            const subtitle=el.querySelector('.python-studio-subtitle').getBoundingClientRect();
                            const parent=el.parentElement,style=getComputedStyle(parent);
                            return subtitle.top>=title.bottom-1 && el.clientWidth>=parent.clientWidth-parseFloat(style.paddingLeft)-parseFloat(style.paddingRight)-3;
                        }"""),(width,key,"runtime must not be squeezed beside its heading"))
                        expect(studio.locator("[data-python-test]")).to_be_visible()
                    self.assertTrue(page.locator(".fv-tabs").evaluate("el=>el.scrollWidth<=el.clientWidth+2"))
                    self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),width+3,(width,key))
                page.goto(self.live_server_url + reverse("learning:df_laboratories",args=["df001"]))
                for row in page.locator(".df-lab-row").all():
                    self.assertTrue(row.evaluate("""el=>{
                        const title=el.querySelector('strong'),status=el.querySelector('.df-lab-status');
                        if(!title||!status)return false;
                        const a=title.getBoundingClientRect(),b=status.getBoundingClientRect();
                        return el.scrollWidth<=el.clientWidth+2 && (b.top>=a.bottom-1||b.left>=a.right-1);
                    }"""),(width,"laboratory status must not overlap title"))
                context.close()
            browser.close()

class FoundationPracticeStudioBrowserSmoke(StaticLiveServerTestCase):
    def test_practice_entry_feedback_and_native_marking(self):
        import json
        from learning.foundation_v3 import VERSION, curriculum
        from learning.models import FoundationPracticeAttempt
        user = User.objects.create_user(username="practice-studio-smoke")
        User_Registration_Table.objects.create(user=user, active_status="approved", study_path="DS")
        self.client.force_login(user)
        url = reverse("learning:foundation_v3", args=["lab-01"])
        for action in ("learn", "demo"):
            self.assertEqual(self.client.post(url, {"version": VERSION, "action": action}).status_code, 302)
        questions = curriculum()["labs"][0]["questions"]
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
            context.add_cookies([{"name": k, "value": m.value, "url": self.live_server_url}
                                 for k, m in self.client.cookies.items()])
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(self.live_server_url + url + "?stage=practice")
            form = page.locator("[data-classroom-practice]")
            active = form.locator("[data-practice-question]:visible")
            expect(active).to_have_count(1)
            expect(form.locator("[data-practice-count]")).to_have_text(f"0 of {len(questions)} answered")
            form.locator("[data-practice-next]").click()
            expect(form.locator("[data-practice-error]")).to_be_visible()
            by_id = {q["id"]: q for q in questions}
            seen = set()
            for i in range(len(questions)):
                expect(active).to_have_count(1)
                q = by_id[active.locator("input").first.get_attribute("name")]
                self.assertNotIn(q["id"], seen)
                seen.add(q["id"])
                if q["kind"] == "choice":
                    radios = active.locator('input[type="radio"]')
                    answer_index = radios.evaluate_all("(els, answer) => els.findIndex(el => el.value === answer)", q["answer"])
                    self.assertGreaterEqual(answer_index, 0)
                    radios.nth(answer_index).check()
                    expect(active.locator(".fv-choice.is-selected")).to_have_count(1)
                else:
                    answer = json.dumps(q["answer"]) if q["kind"] == "output" else q["answer"]
                    active.locator("input").fill(str(answer))
                expect(active.locator("[data-practice-entry-status]")).to_be_visible()
                expect(active.locator("[data-practice-entry-status]")).to_have_text("Answer entered")
                expect(form.locator("[data-practice-count]")).to_have_text(
                    f"{i + 1} of {len(questions)} answered")
                self.assertEqual(active.locator("[data-practice-entry-status]").evaluate(
                    "(el) => getComputedStyle(el).animationName"), "none")
                form.locator("[data-practice-next]").click()
                if i == 0 and len(questions) > 1:
                    form.locator("[data-practice-back]").click()
                    expect(active.locator("[data-practice-entry-status]")).to_be_visible()
                    form.locator("[data-practice-next]").click()
            expect(form.locator("[data-practice-review]")).to_be_visible()
            form.locator("[data-practice-submit]").click()
            feedback = page.locator("[data-practice-feedback]")
            expect(feedback).to_be_visible()
            self.assertFalse(feedback.evaluate("(el) => el.open"))
            expect(feedback.locator(".practice-feedback-body")).not_to_be_visible()
            expect(feedback.locator(".practice-last-score")).to_contain_text(
                f"{len(questions)}/{len(questions)}")
            expect(page.locator(".practice-studio-header h3")).to_have_text("Want to go again!")
            score = feedback.locator(".practice-last-score strong")
            badge = feedback.locator(".practice-mastered-badge")
            expect(badge).to_be_visible()
            expect(badge).to_contain_text("Mastered")
            self.assertEqual(score.evaluate("(el) => getComputedStyle(el).color"), "rgb(22, 101, 52)")
            self.assertGreaterEqual(score.evaluate("(el) => parseFloat(getComputedStyle(el).fontSize)"), 22)
            self.assertTrue(feedback.evaluate("(el) => el.scrollWidth <= el.clientWidth + 2"))
            self.assertTrue(form.evaluate("(el) => Boolean(el.compareDocumentPosition(document.querySelector('[data-practice-feedback]')) & Node.DOCUMENT_POSITION_FOLLOWING)"))
            feedback.locator(":scope > summary").click()
            expect(feedback.locator(".practice-feedback-item")).to_have_count(len(questions))
            expect(feedback.locator(".practice-feedback-item").first).to_be_visible()
            self.assertFalse(errors, "\n".join(errors))
            browser.close()
        attempt = FoundationPracticeAttempt.objects.get(user=user)
        self.assertEqual(attempt.correct, len(questions))
        self.assertEqual(attempt.total, len(questions))


class Lab01IndependentChallengeBrowserSmoke(StaticLiveServerTestCase):
    def test_inventory_challenge_runs_all_seven_cases(self):
        user = User.objects.create_superuser(username="lab01-inventory-browser")
        self.client.force_login(user)
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width":390,"height":844})
            context.add_cookies([{"name":k,"value":m.value,"url":self.live_server_url}
                                 for k,m in self.client.cookies.items()])
            page = context.new_page()
            page.goto(self.live_server_url+reverse("learning:foundation_v3",args=["lab-01"])+"?stage=lab")
            expect(page.locator("[data-lab01-challenge]")).to_be_visible()
            page.locator("[data-lab-tab=editor]").click()
            editor = page.locator("#foundation-code")
            expect(editor).to_be_visible()
            editor.fill("def convert(count, rate, name):\n    return dict(count=int(count), rate=float(rate), name=name)\n\ndef prepare_record(count, rate, name, active):\n    count, rate = int(count), float(rate)\n    return dict(count=count, rate=rate, name=name.strip(), active=active.strip().lower() == 'true', total=round(count*rate, 2))")
            page.locator("[data-python-test]").click()
            expect(page.locator("[data-python-results]")).to_contain_text("7 / 7 passed",timeout=190000)
            browser.close()


class DictionariesNestedVisualBrowserSmoke(StaticLiveServerTestCase):
    def test_chat_approved_simulations_and_diagrams(self):
        user = User.objects.create_superuser(username="nested-data-visual-smoke")
        self.client.force_login(user)
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            for width in (390, 1366):
                context = browser.new_context(viewport={"width": width, "height": 844})
                context.add_cookies([{"name": k, "value": m.value, "url": self.live_server_url}
                                     for k, m in self.client.cookies.items()])
                page = context.new_page()
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(self.live_server_url + reverse("learning:foundation_v3", args=["lab-06"]) + "?stage=learn")
                root = page.locator("[data-dn-lesson]")
                expect(root.locator("[data-dn-sim]")).to_have_count(9)
                def sim(name):
                    return root.locator(f'[data-dn-sim="{name}"]')
                def click(card, name):
                    card.locator(f'button[data-dn-action="{name}"]').click()
                def output(card):
                    return card.locator("[data-dn-output]")
                for name in ("locker", "phone", "stock", "bag", "nested", "fridge", "basket", "school"):
                    expect(sim(name).locator("svg")).to_be_visible()
                locker = sim("locker")
                click(locker, "food")
                expect(output(locker)).to_contain_text('locker["food"]')
                expect(output(locker)).to_contain_text("Sandwich")
                expect(locker.locator('rect[fill="#dbeafe"][stroke="#2563eb"]')).to_have_count(1)
                phone = sim("phone")
                expect(phone.locator('rect[fill="#7c3aed"]')).to_have_count(1)
                stock = sim("stock")
                stock.get_by_role("radio", name="Rulers").check()
                stock.locator('input[type="number"]').fill("10")
                click(stock, "save")
                expect(output(stock)).to_contain_text('"Rulers": 10')
                stock.locator('input[type="number"]').fill("-1")
                expect(stock.locator('button[data-dn-action="save"]')).to_be_disabled()
                stock.locator('input[type="number"]').fill("7")
                click(stock, "save")
                expect(output(stock)).to_contain_text('"Rulers": 7')
                click(stock, "remove")
                expect(output(stock)).not_to_contain_text('"Rulers":')
                click(stock, "reset")
                expect(output(stock)).to_contain_text('"Pens": 20')
                bag = sim("bag")
                click(bag, "lunchbox")
                click(bag, "fruit")
                expect(output(bag)).to_contain_text('backpack["lunchbox"]["fruit"]')
                expect(output(bag)).to_contain_text("Apple")
                nested = sim("nested")
                click(nested, "next")
                click(nested, "next")
                expect(output(nested)).to_contain_text('backpack["pencil_case"]["pen"]')
                expect(nested.locator('button[data-dn-action="next"]')).to_be_disabled()
                click(nested, "previous")
                expect(output(nested)).to_contain_text('backpack["pencil_case"]')
                fridge = sim("fridge")
                click(fridge, "drinks")
                click(fridge, "index-2")
                expect(output(fridge)).to_contain_text('fridge["drinks"][2]')
                expect(output(fridge)).to_contain_text("Juice")
                basket = sim("basket")
                click(basket, "product-1")
                click(basket, "price")
                expect(output(basket)).to_contain_text('basket[1]["price"]')
                expect(output(basket)).to_contain_text("18.5")
                checkout = sim("checkout")
                for total in ("49.98", "68.48", "148.46"):
                    click(checkout, "next")
                    expect(checkout.locator(".dn-total")).to_have_text("R" + total)
                expect(checkout.locator('button[data-dn-action="next"]')).to_be_disabled()
                click(checkout, "reset")
                expect(checkout.locator(".dn-total")).to_have_text("R0.00")
                expect(root.locator("[data-dn-school-path] .dn-total")).to_have_text("85")
                self.assertTrue(root.evaluate("el => [...el.querySelectorAll('.dn-card')].every(c => c.scrollWidth <= c.clientWidth + 3)"))
                self.assertFalse(errors, "\n".join(errors))
                context.close()
            browser.close()


class CurriculumV5SimulationSmoke(StaticLiveServerTestCase):
    def test_broadcasting_validation_and_branch_feedback(self):
        from django.test import override_settings
        user = User.objects.create_superuser(username="v5-simulation-review")
        self.client.force_login(user)
        with override_settings(BIH_PUBLIC_LEARNING_ENABLED=True, BIH_PUBLIC_LEARNING_PREVIEW=True, ENVIRONMENT="test"):
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(viewport={"width":390,"height":844})
                context.add_cookies([{"name":k,"value":m.value,"url":self.live_server_url}
                                     for k,m in self.client.cookies.items()])
                page = context.new_page()
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                def open_lab(key, simulation):
                    page.goto(self.live_server_url + reverse("learning:foundation_v3",args=[key]) + "?stage=learn")
                    return page.locator('[data-v22-demo="' + simulation + '"]').first
                broadcast = open_lab("lab-11", "broadcast")
                expect(broadcast.locator(".result")).to_contain_text("(2,3)")
                broadcast.locator("select").select_option("(2,)")
                expect(broadcast.locator(".result")).to_contain_text("ValueError")
                broadcast.locator("select").select_option("(2,1)")
                expect(broadcast.locator(".result")).not_to_contain_text("ValueError")
                expect(broadcast.locator(".result")).to_contain_text("72")
                cleaning = open_lab("lab-23", "cleaning-rules")
                cleaning.locator('input[type="text"]').fill("0x10")
                expect(cleaning.locator(".result")).to_contain_text("Missing / failed")
                cleaning.locator('input[type="text"]').fill("16")
                expect(cleaning.locator(".result")).to_contain_text("Pass")
                branch = open_lab("lab-03", "branch-order")
                branch.locator("input[type=range]").fill("92")
                branch.locator("select").select_option("Warning first")
                expect(branch.locator(".result")).to_contain_text("Warning")
                expect(branch.locator('svg rect[fill="#d97706"]')).to_have_count(1)
                self.assertFalse(errors, "\n".join(errors))
                browser.close()


class V5WholeCourseVisualSweep(StaticLiveServerTestCase):
    """Exercise every accessible public-source, professional and SQL visual.
    This is interaction/render coverage, not a substitute for academic review."""
    def test_all_accessible_visual_controls(self):
        import re
        from django.test import override_settings
        from learning.public_learning import catalogue
        from learning.v22_source import source_manifest
        from learning.df_professional import KEYS, sections
        from learning.sql_mastery import lessons
        from learning.v5_sql_visual_audit import EXPECTATIONS, audit_sql_visual
        admin = User.objects.create_superuser(username="v5-whole-visual-audit")
        self.client.force_login(admin)
        with override_settings(BIH_PUBLIC_LEARNING_ENABLED=True, BIH_PUBLIC_LEARNING_PREVIEW=True,
                               ENVIRONMENT="test", BIH_V4_ANALYTICS_ENABLED=False):
            manifest = source_manifest()
            expected_source = {demo for parts in manifest["parts"].values() for part in parts
                               for demo in re.findall(r'data-v22-demo="([^"]+)"', part.get("html",""))}
            seen_source = set()
            seen_sql = set()
            seen_professional = set()
            errors = []
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(viewport={"width":390,"height":844}, reduced_motion="reduce")
                context.add_cookies([{"name":k,"value":v.value,"url":self.live_server_url}
                                     for k,v in self.client.cookies.items()])
                page = context.new_page()
                page.on("pageerror", lambda error: errors.append(str(error)))
                def visit(url):
                    response = page.goto(self.live_server_url + url, wait_until="load")
                    self.assertEqual(response.status, 200, url)
                def exercise(card, identity):
                    self.assertTrue(card.is_visible(), identity)
                    # Exercise each slider endpoint, every select option, and text
                    # changes without opening actual network/runtime sessions.
                    result = card.evaluate("""root => {
                        const fields = [...root.querySelectorAll('input[type=range],select,input[type=text],input[type=checkbox],input[type=radio]')];
                        let operations = 0;
                        for(const el of fields) {
                            if(!el.isConnected || el.disabled || el.closest('[hidden]')) continue;
                            let old = el.value;
                            const oldChecked = el.checked;
                            const choices = el.tagName==='SELECT' ? [...el.options].filter(o=>!o.disabled).map(o=>o.value) :
                                el.type==='range' ? [el.min,el.max] : el.type==='text' ? ['', '12'] : [true,false];
                            for(const value of choices) {
                                if(!el.isConnected) break;
                                if(el.type==='checkbox'||el.type==='radio') el.checked=value;
                                else el.value=value;
                                el.dispatchEvent(new Event('input',{bubbles:true}));
                                el.dispatchEvent(new Event('change',{bubbles:true}));
                                operations++;
                            }
                            if(el.isConnected) {
                                el.value=old; el.checked=oldChecked;
                                el.dispatchEvent(new Event('input',{bubbles:true}));
                                el.dispatchEvent(new Event('change',{bubbles:true}));
                            }
                        }
                        return {operations,text:root.textContent.trim(), width:root.clientWidth, scroll:root.scrollWidth};
                    }""")
                    self.assertTrue(result["text"], identity)
                    self.assertNotIn("This teaching visual could not be rendered.",result["text"],identity)
                    self.assertLessEqual(result["scroll"],result["width"]+4,identity)
                from .route_consolidation import canonical_paths
                source_urls = sorted(canonical_paths(catalogue()["lessons"]))
                for url in source_urls:
                    visit(url)
                    for card in page.locator("[data-v22-demo]").all():
                        card.evaluate("el => { for(let parent=el.parentElement;parent;parent=parent.parentElement) if(parent.tagName==='DETAILS')parent.open=true; }")
                        identity = card.get_attribute("data-v22-demo")
                        expect(card).to_have_attribute("data-v22-mounted","true")
                        exercise(card, identity)
                        seen_source.add(identity)
                    for card in page.locator(".df-card[data-format-diagram]").all():
                        exercise(card, "file-format")
                self.assertEqual(seen_source, expected_source)
                self.assertEqual(len(seen_source),54)
                for lesson in lessons():
                    visit(reverse("learning:sql_lesson",args=[lesson["id"]]))
                    expected = {v["id"] for v in lesson["visuals"]}
                    actual = set()
                    for card in page.locator("[data-sql-visual]").all():
                        identity = card.get_attribute("data-sql-visual")
                        exercise(card,identity)
                        audit_sql_visual(self, card, identity)
                        actual.add(identity)
                    self.assertEqual(actual,expected,lesson["id"])
                    seen_sql.update(actual)
                self.assertEqual(len(seen_sql),59)
                self.assertEqual(seen_sql, set(EXPECTATIONS))
                for key in KEYS:
                    visit(reverse("learning:df_professional",args=[key]))
                    expected = set(re.findall(r'\[\[visual:([a-z0-9-]+)\]\]', sections("df_original.md")[key] + sections("df_visual_extension.md")[key]))
                    actual = set()
                    for card in page.locator("[data-df-visual]").all():
                        identity=card.get_attribute("data-df-visual")
                        exercise(card,identity)
                        actual.add(identity)
                    self.assertTrue(expected.issubset(actual), (key,expected-actual))
                    seen_professional.update(actual)
                self.assertTrue(seen_professional)
                self.assertFalse(errors, "\n".join(errors))
                browser.close()


class V5ExecutablePreviewBrowserSmoke(StaticLiveServerTestCase):
    def test_core_professional_and_sql_review_runtimes(self):
        import inspect
        import json
        from . import v5_reference_a, v5_professional_reference_b, v5_sql_reference
        from .curriculum_v5 import ROOT
        from .models import LessonSubmission, SubmissionGrade, FoundationPracticeAttempt, FoundationUnitProgress
        from v4learning.models import LabDraft
        user=User.objects.create_superuser(username="v5-executable-browser")
        self.client.force_login(user)
        sql_refs=json.loads((ROOT / "sql_references.json").read_text(encoding="utf-8"))
        entries=[
            (reverse("learning:foundation_v3",args=["lab-01"])+"?stage=lab&v5_preview=1",
             "python",inspect.getsource(v5_reference_a.inventory_batch),"def inventory_batch(records):\n    return None",3),
            (reverse("learning:df_laboratory",args=["df005","df005-l01"])+"?v5_preview=1",
             "python",inspect.getsource(v5_professional_reference_b.sample_interval),"def sample_interval(values,sigma):\n    return None",2),
            (reverse("learning:sql_lab",args=["sql-l04"])+"?v5_preview=1",
             "sql",sql_refs["sql-l04"],"SELECT 999;",2),
            (reverse("learning:sql_lab",args=["sql-l22"])+"?v5_preview=1",
             "python",inspect.getsource(v5_sql_reference.lookup_names),"def lookup_names(records,name,min_score):\n    return None",2),
        ]
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True)
            context=browser.new_context(viewport={"width":390,"height":844})
            context.add_cookies([{"name":k,"value":m.value,"url":self.live_server_url} for k,m in self.client.cookies.items()])
            page=context.new_page()
            for url,language,correct,wrong,count in entries:
                with self.subTest(url=url):
                    page.goto(self.live_server_url+url)
                    review=page.locator("[data-v5-executable-review]")
                    expect(review).to_be_visible()
                    editor=review.locator("#v5-review-code")
                    self.assertTrue(editor.evaluate("el => !el.form"))
                    run=review.locator("[data-python-test]" if language=="python" else "[data-eng-test]")
                    result=review.locator("[data-python-results]" if language=="python" else "[data-eng-results]")
                    # Reveal inner SQL Studio when the original page is already open.
                    studio=run.locator("xpath=ancestor::details[1]")
                    if not studio.evaluate("el => el.open"):
                        studio.locator(":scope > summary").click()
                    editor.fill(wrong)
                    run.click()
                    expect(result).to_contain_text(f"0 / {count} passed",timeout=190000)
                    editor.fill(correct)
                    run.click()
                    expect(result).to_contain_text(f"{count} / {count} passed",timeout=190000)
            browser.close()
        for model in (LessonSubmission,SubmissionGrade,FoundationPracticeAttempt,FoundationUnitProgress,LabDraft):
            self.assertEqual(model.objects.count(),0)


class DS101MathTypographyBrowserSmoke(StaticLiveServerTestCase):
    def test_matrix_fences_cover_every_row_and_equations_scroll_locally(self):
        from pathlib import Path
        from .reader import format_display_math

        css = (Path(__file__).parent / "static/learning/ds101.css").read_text()
        addition = r"\begin{bmatrix}20\\10\\15\end{bmatrix}+\begin{bmatrix}30\\15\\10\end{bmatrix}=\begin{bmatrix}50\\25\\25\end{bmatrix}"
        norm = r"\|\mathbf{x}\|_2=\sqrt{\sum_{i=1}^n x_i^2}"
        wide = "+".join([addition] * 10)
        equations = "".join(f'<div class="bih-display-math">{format_display_math(formula)}</div>'
                            for formula in (addition, norm, wide))
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            for width in (320, 390, 1366):
                page = browser.new_page(viewport={"width": width, "height": 844})
                page.set_content('<main class="ds101-classroom"><article class="academic-note">'
                                 + equations + '</article></main>')
                page.add_style_tag(content="body{margin:0;font:16px/1.75 Arial,sans-serif}"
                                   "article{margin:0 16px;max-width:800px}" + css)
                matrices = page.locator(".bih-display-math").first.locator(".bih-square-matrix")
                expect(matrices).to_have_count(3)
                self.assertTrue(matrices.evaluate_all("""tables => tables.every(table => {
                    const box = table.getBoundingClientRect();
                    const style = getComputedStyle(table);
                    const rows = [...table.querySelectorAll('mtr')].map(row => row.getBoundingClientRect());
                    return rows.length === 3 && box.height > rows[0].height * 2
                        && rows.every(row => row.top >= box.top - 1 && row.bottom <= box.bottom + 1)
                        && parseFloat(style.borderLeftWidth) >= 2
                        && parseFloat(style.borderRightWidth) >= 2
                        && style.backgroundImage.includes('linear-gradient');
                })"""), f"Matrix bracket geometry at {width}px")
                expect(page.locator(".bih-display-math").nth(1).locator("msqrt")).to_be_visible()
                self.assertTrue(page.locator(".bih-display-math").nth(1).locator("math").evaluate(
                    "(math) => parseFloat(getComputedStyle(math).fontSize) >= 18"))
                self.assertTrue(page.locator(".bih-display-math").nth(2).evaluate("""box => {
                    const math = box.querySelector('math');
                    const startsVisible = math.getBoundingClientRect().left >= box.getBoundingClientRect().left - 1;
                    box.scrollLeft = box.scrollWidth;
                    return startsVisible && box.scrollLeft > 0
                        && document.documentElement.scrollWidth <= window.innerWidth + 1;
                }"""), f"Local equation scrolling at {width}px")
                page.close()
            browser.close()


class GatewayPracticalBrowserSmoke(StaticLiveServerTestCase):
    def test_issued_runtimes_autosave_and_mobile_recovery(self):
        from urllib.parse import urlsplit
        from unittest.mock import patch
        from django.test import override_settings
        from .models import GatewayPracticalAttempt, GatewayPracticalGrade

        host = "learn.beaconinnovationhub.co.za"
        origin = f"http://{host}:{urlsplit(self.live_server_url).port}"
        namespace = "public_learning:ds101_gateway_practical"
        user = User.objects.create_user(username="gateway-practical-browser")
        User_Registration_Table.objects.create(user=user, active_status="approved", study_path="DS")
        self.client.force_login(user)
        with override_settings(ALLOWED_HOSTS=[host, "localhost", "127.0.0.1"],
                               BIH_PUBLIC_LEARNING_ENABLED=True,
                               BIH_DS101_GATEWAY_PRACTICAL_ENABLED=True), \
             patch("learning.ds101_gateway_practical_views.participant_foundation", return_value={"passed":True}), \
             patch("learning.ds101_gateway_practical_views.module_verified", return_value=True), \
             sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=[
                f"--host-resolver-rules=MAP {host} 127.0.0.1",
                f"--proxy-bypass-list={host};localhost;127.0.0.1",
                f"--unsafely-treat-insecure-origin-as-secure={origin}"])
            context = browser.new_context(viewport={"width":390,"height":844}, reduced_motion="reduce")
            context.add_cookies([{"name":k,"value":m.value,"url":origin}
                                 for k,m in self.client.cookies.items()])
            page=context.new_page()
            errors=[]
            diagnostics=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("console",lambda msg:diagnostics.append("console: "+msg.text[:400]) if msg.type=="error" else None)
            page.on("requestfailed",lambda req:diagnostics.append("request failed: "+req.url[:180]+" "+str(req.failure)[:250]))
            page.on("response",lambda res:diagnostics.append(f"runtime HTTP {res.status}: {res.url[:200]}") if "/learning/python/frame/" in res.url or res.status>=400 else None)

            def verify_output(panel, selector, expected):
                try:
                    expect(panel.locator(selector)).to_contain_text(expected,timeout=190000)
                except AssertionError as exc:
                    self.fail(f"{exc}\nPanel: {panel.inner_text()[-2500:]}\nPage errors: {errors}\nBrowser diagnostics: {diagnostics[-25:]}")
            page.goto(origin+reverse(namespace), wait_until="load")
            with page.expect_response(lambda response: response.request.method == "POST"
                                      and response.url == origin+reverse(namespace)) as started:
                page.get_by_role("button",name="Start practical examination").click()
            self.assertEqual(started.value.status,302,
                             f"Exam start POST rejected: HTTP {started.value.status}; {page.locator('body').inner_text()[:800]}")
            expect(page.locator("#task-b1")).to_be_visible()
            expect(page.locator("#task-b2")).not_to_be_visible()
            sql=page.locator("#task-b1 [data-eng-studio]")
            page.locator("#b1-editor").fill("SELECT COUNT(*) AS order_count FROM orders;")
            with page.expect_response(lambda res: "/learning/python/frame/" in res.url and res.request.resource_type=="document",timeout=15000) as runtime:
                sql.locator("[data-eng-run]").click()
            self.assertEqual(runtime.value.status,200,f"Runtime frame request failed: {runtime.value.status}; errors={errors}; diagnostics={diagnostics}")
            verify_output(sql,"[data-eng-results]","4")
            # Verify new runs start from the issued fixture, not prior mutations.
            page.locator("#b1-editor").fill("DELETE FROM deliveries; SELECT COUNT(*) FROM deliveries;")
            sql.locator("[data-eng-run]").click()
            expect(sql.locator("[data-eng-status]")).to_contain_text("Finished",timeout=190000)
            page.locator("#b1-editor").fill("SELECT COUNT(*) AS attempts FROM deliveries;")
            sql.locator("[data-eng-run]").click()
            verify_output(sql,"[data-eng-results]","4")

            for key,code,expected in (
                ("b2","print(len(records))","12"),
                ("b3","import numpy as np\nprint(np.asarray(features).shape)","(8, 3)"),
                ("b4","print(0 < p < 1 and 0 < stock < n and trials == 5000)","True"),
            ):
                page.locator(f"[data-gateway-tab={key}]").click()
                expect(page.locator(f"#task-{key}")).to_be_visible()
                page.locator(f"#{key}-editor").fill(code)
                panel=page.locator(f"#task-{key} [data-python-studio]")
                panel.locator("[data-python-run]").click()
                verify_output(panel,"[data-python-output]",expected)

            page.locator("#b4-explanation").fill("Saved across a reload")
            expect(page.locator("#gateway-save-status")).to_have_text("Saved on server.",timeout=30000)
            # Playwright's synchronous API runs an asyncio loop on this thread.
            # Read the persisted draft through an independent synchronous worker.
            from concurrent.futures import ThreadPoolExecutor
            from django.db import connections

            def read_draft():
                try:
                    return GatewayPracticalAttempt.objects.filter(user_id=user.pk).values("pk","answers","status").get()
                finally:
                    connections.close_all()

            with ThreadPoolExecutor(max_workers=1) as worker:
                draft=worker.submit(read_draft).result(timeout=15)
            self.assertEqual(draft["status"],"open")
            self.assertEqual(draft["answers"]["b4"]["explanation"],"Saved across a reload")
            self.assertEqual(draft["answers"]["b1"]["code"],"SELECT COUNT(*) AS attempts FROM deliveries;")
            page.reload(wait_until="load")
            expect(page.locator("#b4-explanation")).to_have_value("Saved across a reload")
            page.locator("[data-gateway-tab=b1]").click()
            expect(page.locator("#b1-editor")).to_have_value("SELECT COUNT(*) AS attempts FROM deliveries;")
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),390)
            page.once("dialog",lambda dialog:dialog.accept())
            page.get_by_role("button",name="Submit final answers").click()
            expect(page.get_by_text("Submitted and locked.",exact=True)).to_be_visible()
            self.assertFalse(errors,errors)
            browser.close()

        # The browser event loop has exited; final ORM assertions are safe here.
        self.assertFalse(GatewayPracticalGrade.objects.exists())
        attempt=GatewayPracticalAttempt.objects.get(pk=draft["pk"],user=user)
        self.assertEqual(attempt.status,"submitted")
        self.assertEqual(attempt.answers,draft["answers"])


class GatewayProjectBrowserSmoke(StaticLiveServerTestCase):
    def test_project_no_javascript_download_draft_and_final_submission(self):
        from hashlib import sha256
        from io import BytesIO
        import json
        from urllib.parse import urlsplit
        from unittest.mock import patch
        from zipfile import ZipFile
        from django.test import override_settings
        from .models import GatewayProjectAttempt, GatewayProjectGrade

        host = "learn.beaconinnovationhub.co.za"
        origin = f"http://{host}:{urlsplit(self.live_server_url).port}"
        namespace = "public_learning:ds101_gateway_project"
        user = User.objects.create_user(username="gateway-project-browser")
        User_Registration_Table.objects.create(user=user, active_status="approved", study_path="DS")
        self.client.force_login(user)
        commit = "https://github.com/synthetic/mnandi-browser/commit/"+"a"*40
        with override_settings(ALLOWED_HOSTS=[host,"localhost","127.0.0.1"],
                               BIH_PUBLIC_LEARNING_ENABLED=True,
                               BIH_DS101_GATEWAY_PROJECT_ENABLED=True,
                               BIH_DS101_PROJECT_DATASET_SECRET="test-only-project-dataset-secret-never-production"), \
             patch("learning.ds101_gateway_project_views.participant_foundation",return_value={"passed":True}), \
             patch("learning.ds101_gateway_project_views.module_verified",return_value=True), \
             sync_playwright() as p:
            browser=p.chromium.launch(headless=True,args=[
                f"--host-resolver-rules=MAP {host} 127.0.0.1",
                f"--proxy-bypass-list={host};localhost;127.0.0.1"])
            context=browser.new_context(viewport={"width":390,"height":844},java_script_enabled=False,
                                        accept_downloads=True,reduced_motion="reduce")
            context.route("https://fonts.googleapis.com/**",lambda route:route.abort())
            context.add_cookies([{"name":k,"value":m.value,"url":origin}
                                 for k,m in self.client.cookies.items()])
            page=context.new_page()
            page.goto(origin+reverse(namespace),wait_until="load")
            with page.expect_response(lambda res:res.request.method=="POST" and res.url==origin+reverse(namespace)) as started:
                page.get_by_role("button",name="Start independent project").click()
            self.assertEqual(started.value.status,302)
            expect(page.get_by_role("heading",name="Submit evidence")).to_be_visible()
            digest=page.locator("#project-digest").input_value()
            with page.expect_download() as download:
                page.get_by_role("link",name="Download issued dataset ZIP").click()
            payload=download.value.path().read_bytes()
            self.assertEqual(sha256(payload).hexdigest(),digest)
            with ZipFile(BytesIO(payload)) as z:
                self.assertEqual(len(json.loads(z.read("manifest.json"))["files"]),10)
                self.assertEqual(len(z.namelist()),11)
            page.locator("#project-commit").fill(commit)
            page.locator("#project-run").fill("Run tests in an isolated environment.")
            page.locator("#project-provenance").fill("Preserve manifest and experiment seed.")
            for i in range(1,8):
                page.locator(f"#project-c{i}").fill(f"Evidence C{i} in report/findings.md")
            page.locator('input[name="attestation"]').check()
            page.get_by_role("button",name="Save draft").click()
            expect(page.locator("#project-c1")).to_have_value("Evidence C1 in report/findings.md")
            page.reload(wait_until="load")
            expect(page.locator("#project-commit")).to_have_value(commit)
            expect(page.locator("#project-c7")).to_have_value("Evidence C7 in report/findings.md")
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),390)
            page.get_by_role("button",name="Submit final project").click()
            expect(page.get_by_text("Project submitted and locked.",exact=True)).to_be_visible()
            expect(page.get_by_role("button",name="Submit final project")).to_have_count(0)
            browser.close()
        # ORM assertions run only after Playwright's event loop exits.
        row=GatewayProjectAttempt.objects.get(user=user)
        self.assertEqual(row.status,"submitted")
        self.assertEqual(row.answers["commit_url"],commit)
        self.assertEqual(row.answers["dataset_sha256"],digest)
        self.assertEqual(bytes(row.dataset.learner_archive),payload)
        self.assertFalse(GatewayProjectGrade.objects.exists())


class GatewaySupervisedBrowserSmoke(StaticLiveServerTestCase):
    def test_assigned_defence_and_live_coding_runtime(self):
        from datetime import timedelta
        from urllib.parse import urlsplit
        from unittest.mock import patch
        from django.test import override_settings
        from django.utils import timezone
        from users.models import RoleGrant
        from .models import (GatewayProjectAttempt,GatewayProjectGrade,GatewaySupervisedSession,
                             GatewayDefenceGrade,GatewayLiveCodingGrade)
        from .ds101_gateway_project import VERSION as PROJECT_VERSION,rubric_snapshot
        from .ds101_gateway_supervised import VERSION,defence_snapshot,issue_challenge

        host="learn.beaconinnovationhub.co.za"
        origin=f"http://{host}:{urlsplit(self.live_server_url).port}"
        ns="public_learning:ds101_gateway_supervised"
        candidate=User.objects.create_user(username="live-browser-candidate")
        assessor=User.objects.create_user(username="live-browser-assessor")
        for user in (candidate,assessor):
            User_Registration_Table.objects.create(user=user,active_status="approved",study_path="DS")
        RoleGrant.objects.create(user=assessor,role=RoleGrant.Role.ASSESSOR)
        project=GatewayProjectAttempt.objects.create(user=candidate,version=PROJECT_VERSION,rubric=rubric_snapshot(),
            answers={"commit_url":"https://github.com/synthetic/live/commit/"+"a"*40,"evidence":{"c2":"Reconciled SQL"}},
            started_at=timezone.now()-timedelta(days=2),deadline=timezone.now()+timedelta(days=5),
            submitted_at=timezone.now()-timedelta(days=1),status="submitted")
        GatewayProjectGrade.objects.create(attempt=project,reviewer=assessor,marks={},verification={},total=32,
            repository_verified=True,feedback="Verified")
        session=GatewaySupervisedSession(project=project,assessor=assessor,scheduled_by=assessor,
            version=VERSION,scheduled_at=timezone.now()-timedelta(minutes=1),defence_questions=defence_snapshot())
        session.challenge,session.private_control=issue_challenge(session.pk,"category")
        session.save()
        from django.test import Client
        learner_client=Client();learner_client.force_login(candidate)
        reviewer_client=Client();reviewer_client.force_login(assessor)
        with override_settings(ALLOWED_HOSTS=[host,"localhost","127.0.0.1"],
                               BIH_PUBLIC_LEARNING_ENABLED=True,
                               BIH_DS101_GATEWAY_SUPERVISED_ENABLED=True), \
             patch("learning.ds101_gateway_supervised_views.participant_foundation",return_value={"passed":True}), \
             patch("learning.ds101_gateway_supervised_views.module_verified",return_value=True), \
             sync_playwright() as p:
            browser=p.chromium.launch(headless=True,args=[
                f"--host-resolver-rules=MAP {host} 127.0.0.1",
                f"--proxy-bypass-list={host};localhost;127.0.0.1",
                f"--unsafely-treat-insecure-origin-as-secure={origin}"])
            lc=browser.new_context(viewport={"width":390,"height":844},reduced_motion="reduce")
            rc=browser.new_context(viewport={"width":1000,"height":800})
            for ctx,client in ((lc,learner_client),(rc,reviewer_client)):
                ctx.add_cookies([{"name":k,"value":m.value,"url":origin} for k,m in client.cookies.items()])
            learner=lc.new_page();reviewer=rc.new_page()
            errors=[]
            learner.on("pageerror",lambda e:errors.append(str(e)))
            learner.goto(origin+reverse(ns+"_candidate",args=[session.pk]),wait_until="load")
            expect(learner.get_by_text("Waiting for the assigned assessor to start the defence.")).to_be_visible()
            expect(learner.get_by_text(session.challenge["prompt"],exact=True)).to_have_count(0)
            reviewer.goto(origin+reverse(ns+"_assessor",args=[session.pk]),wait_until="load")
            reviewer.get_by_role("button",name="Start 20-minute defence").click()
            expect(reviewer.get_by_role("heading",name="Technical defence",exact=True)).to_be_visible()
            learner.reload(wait_until="load")
            expect(learner.get_by_role("heading",name="Technical defence in progress")).to_be_visible()
            expect(learner.get_by_text(session.defence_questions[0]["prompt"],exact=True)).to_have_count(0)
            for q in session.defence_questions:
                reviewer.locator(f'#{q["key"]}-mark').fill(str(q["maximum"]))
                reviewer.locator(f'#{q["key"]}-evidence').fill("Observed independent reasoning.")
            reviewer.locator("#defence-feedback").fill("Verified defence.")
            reviewer.get_by_role("button",name="Record defence and close").click()
            expect(reviewer.get_by_role("button",name="Start 30-minute coding session")).to_be_visible()
            reviewer.get_by_role("button",name="Start 30-minute coding session").click()
            learner.reload(wait_until="load")
            expect(learner.get_by_role("heading",name="Live coding · Unseen product category")).to_be_visible()
            learner.locator("#live-code").fill("print(len(records))")
            panel=learner.locator("[data-python-studio]")
            panel.locator("[data-python-run]").click()
            expect(panel.locator("[data-python-output]")).to_contain_text("4",timeout=190000)
            learner.locator("#live-explanation").fill("Counted supplied records.")
            learner.locator("#live-evidence").fill("Four records.")
            learner.get_by_role("button",name="Save code").click()
            expect(learner.locator("#live-code")).to_have_value("print(len(records))")
            learner.reload(wait_until="load")
            expect(learner.locator("#live-explanation")).to_have_value("Counted supplied records.")
            self.assertLessEqual(learner.evaluate("document.documentElement.scrollWidth"),390)
            learner.get_by_role("button",name="Submit final code").click()
            expect(learner.get_by_text("Code submitted and locked.",exact=True)).to_be_visible()
            expect(learner.get_by_text("Private novel input and verification controls")).to_have_count(0)
            reviewer.reload(wait_until="load")
            expect(reviewer.get_by_text("Private novel input and verification controls")).to_be_visible()
            self.assertFalse(errors,errors)
            browser.close()
        session.refresh_from_db()
        self.assertEqual(session.phase,"coding_done")
        self.assertEqual(session.coding_answers["code"],"print(len(records))")
        self.assertEqual(GatewayDefenceGrade.objects.get(session=session).total,15)
        self.assertFalse(GatewayLiveCodingGrade.objects.filter(session=session).exists())


# Included in the existing Browser Runtime Smoke workflow.
from .ds201_lab_browser import DS201LabBrowserSmoke  # noqa: E402,F401


class StudioV12BrowserSmoke(StaticLiveServerTestCase):
    """Test actual Django template and bundled JS with synthetic episodes, without network."""
    def test_studio_scene_controls_and_mobile_layout(self):
        from pathlib import Path
        import re
        from django.template.loader import render_to_string
        from .studio_library import source_map, build_episode
        root = Path(__file__).parent / "static/learning"
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            for identity, expected in [(("cdf","v4-00-data-and-information"),"Mean"),
                                       (("ds101","linear-matrices"),"Order totals"),
                                       (("ds101","linear-vectors"),"Scaled norm"),
                                       (("ds101","calculus-optimisation"),"Profit"),
                                       (("ds101","probability-bayes"),"Precision"),
                                       (("ds101","responsible-data-science"),None)]:
                with self.subTest(episode=identity):
                    data = build_episode(source_map()[identity])
                    html = render_to_string("studio_episode.html",{
                        "episode":data,"course":identity[0],"course_title":"Studio test",
                        "languages":[{"code":"en","label":"English"}]})
                    # StaticLiveServerTestCase owns test DB; this isolated document loads exact local assets.
                    html = re.sub(r'<link rel="stylesheet"[^>]*>',"",html)
                    html = re.sub(r'<script src="[^"]+" defer></script>',"",html)
                    page = browser.new_page(viewport={"width":360,"height":800})
                    page.route("**/*",lambda route:route.abort())
                    errors=[]
                    page.on("pageerror",lambda e:errors.append(str(e)))
                    page.set_content(html)
                    for css in ("studio.css","studio_library.css"):
                        page.add_style_tag(path=str(root / css))
                    for js in ("studio_models.js","studio_visuals.js","studio_episode.js"):
                        page.add_script_tag(path=str(root / js))
                    page.locator("#episode-next").click()
                    expect(page.locator("#episode-visual")).to_be_visible()
                    expect(page.locator("#episode-visual .visual-steps li")).to_have_count(1)
                    page.get_by_role("button",name="Next step",exact=True).click()
                    expect(page.locator("#episode-visual .visual-steps li")).to_have_count(2)
                    for _ in range(4):
                        page.locator("#episode-next").click()
                    expect(page.locator("#episode-position")).to_have_text("Turn 6 of 8")
                    if expected:
                        expect(page.locator("#episode-visual")).to_contain_text(expected)
                        before=page.locator(".studio-metrics").inner_text()
                        spec=data["simulation"]
                        alternative=next(v for v in spec["values"] if v!=spec["initial"])
                        page.locator("#episode-visual select").select_option(str(alternative))
                        self.assertNotEqual(before,page.locator(".studio-metrics").inner_text())
                    else:
                        expect(page.locator("#episode-visual .visual-steps li")).to_have_count(1)
                    page.locator("#episode-show-visual").uncheck()
                    expect(page.locator("#episode-visual")).to_be_hidden()
                    page.locator("#episode-show-visual").check()
                    expect(page.locator("#episode-visual")).to_be_visible()
                    page.locator("#episode-next").click()
                    expect(page.locator("#episode-checkpoint")).to_be_visible()
                    expect(page.locator("#episode-play")).to_be_disabled()
                    page.locator("#episode-reveal").click()
                    expect(page.locator("#episode-feedback")).to_be_visible()
                    page.locator("#episode-reset").click()
                    expect(page.locator("#episode-position")).to_have_text("Turn 1 of 8")
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"))
                    self.assertFalse(errors,errors)
                    page.close()
            browser.close()
