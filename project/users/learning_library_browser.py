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
            expect(page.locator("[data-course-card]")).to_have_count(3)
            expect(page.locator(".cl-field-nav [aria-current=page]")).to_have_text("Data Science")
            page.get_by_role("searchbox").fill("NumPy")
            page.get_by_role("button", name="Search", exact=True).click()
            expect(page.locator("[data-course-card]")).to_have_count(1)
            page.get_by_role("button", name="Specialisation").click()
            expect(page.get_by_text("No matching courses")).to_be_visible()
            page.get_by_role("link", name="Clear filters").click()
            expect(page.locator('a[href="/learn/common-data-foundations/"]')).to_be_visible()
            expect(page.locator('a[href="/learn/ds101/"]')).to_be_visible()
            expect(page.locator('a[href="/learn/ds201/"]')).to_be_visible()
            page.locator('a[href="/learn/ds201/"]').click()
            expect(page.get_by_text("V1.8 public teaching release", exact=False)).to_be_visible()
            expect(page.locator('a[href="/learn/ds201/labs/"]')).to_have_count(0)
            page.locator('nav[aria-label="DS201 course contents"]').get_by_role("link", name="Analysis of Variance (ANOVA)", exact=False).click()
            expect(page.get_by_role("heading", name="Manual one-way ANOVA: every calculation")).to_be_visible()
            practice = page.locator("#ds201-academic-practice")
            expect(practice).to_be_visible()
            expect(practice.locator("details")).not_to_have_attribute("open", "")
            practice.get_by_text("Show worked explanation", exact=True).click()
            expect(practice.locator("details")).to_have_attribute("open", "")
            expect(page.get_by_role("heading", name="Academic references and further reading")).to_be_visible()
            expect(page.locator('a[href="/learn/ds201/labs/"]')).to_have_count(0)
            page.go_back()
            page.go_back()
            expect(page.get_by_role("link", name="Enter classroom")).to_have_count(0)
            page.set_viewport_size({"width":360,"height":800})
            drawer = page.locator("[data-field-drawer]")
            expect(drawer).not_to_have_attribute("open", "")
            drawer.locator("summary").click()
            expect(drawer).to_have_attribute("open", "")
            drawer.get_by_role("link", name="Cybersecurity").click()
            expect(page.get_by_text("No public courses published yet")).to_be_visible()
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),360)
            self.assertFalse(errors,errors)
            offline = browser.new_context(java_script_enabled=False, viewport={"width":360,"height":800}, reduced_motion="reduce")
            offline.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            static = offline.new_page()
            static.goto(url + "/fields/data-analytics/", wait_until="domcontentloaded")
            expect(static.get_by_role("link", name="Open course")).to_be_visible()
            static.get_by_role("searchbox").fill("unavailable")
            static.get_by_role("button", name="Search", exact=True).click()
            expect(static.get_by_text("No matching courses")).to_be_visible()
            self.assertLessEqual(static.evaluate("document.documentElement.scrollWidth"),360)
            browser.close()

    def test_ds101_public_classroom_and_interactive_controls(self):
        port = urlsplit(self.live_server_url).port
        url = f"http://{HOST}:{port}"
        with sync_playwright() as p:
            browser = p.chromium.launch(args=[f"--host-resolver-rules=MAP {HOST} 127.0.0.1", "--no-proxy-server"])
            page = browser.new_page(viewport={"width": 360, "height": 800})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(url + "/fields/data-science/", wait_until="domcontentloaded")
            page.locator('a[href="/learn/ds101/"]').click()
            expect(page.get_by_role("heading", name="DS101 — Data Science Foundations", exact=True)).to_be_visible()
            expect(page.get_by_text("Final Level 1 gateway challenge is a separate planned release.")).to_be_visible()
            keys = ["scientific-workflow", "problem-types", "populations-and-samples", "research-objectives", "responsible-data-science"]
            defaults = [
                ["Total: 300.0 kW", "Pearson r ="],
                ["Saturday forecast: 550 units", "Penalty: R750"],
                ["Population mean:", "Actual: 10.0%"],
                ["On time: 88.00%", "Relative change: 30.77%"],
                ["Survey: 77.0%", "Signed error: 4.00%", "Synthetic direct identifiers visible."]
            ]
            for key, expected, math_count in zip(keys, defaults, [5, 10, 8, 8, 9], strict=True):
                page.goto(url + "/learn/ds101/lesson/" + key + "/", wait_until="domcontentloaded")
                expect(page.locator(".bih-display-math math")).to_have_count(math_count)
                for equation in page.locator(".bih-display-math math").all():
                    expect(equation).to_be_visible()
                prose = page.locator(".ds101-classroom .academic-note").inner_text()
                self.assertNotRegex(prose, r"(?m)^\s*\$")
                self.assertNotRegex(prose, r"\\(?:frac|max|quad|mathrm|sum|bar|hat|Delta|times|approx|leq)\b")
                expect(page.locator(".bih-display-math").first).not_to_contain_text("$")
                cards = page.locator("[data-ds101]")
                expect(cards).to_have_count(len(expected))
                for i, output in enumerate(expected):
                    expect(cards.nth(i).locator(".ds101-result")).to_contain_text(output)
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 360)
                expect(page.get_by_text("Marking guide", exact=True)).to_have_count(0)
            page.locator('[data-ds101="11"] select').select_option("Aggregated")
            expect(page.locator('[data-ds101="11"] table')).to_contain_text("83%")
            page.goto(url + "/learn/ds101/lesson/problem-types/", wait_until="domcontentloaded")
            order = page.locator('[data-ds101="4"] input[type="range"]').nth(2)
            order.fill("300")
            expect(page.locator('[data-ds101="4"] .ds101-result')).to_contain_text("Penalty: R0")
            page.goto(url + "/learn/ds101/lesson/populations-and-samples/", wait_until="domcontentloaded")
            page.locator('[data-ds101="5"] input[type="range"]').fill("100")
            expect(page.locator('[data-ds101="5"] .ds101-result')).to_contain_text("Signed error: 0.00")
            page.locator('[data-ds101="6"] input[type="range"]').nth(1).fill("50")
            expect(page.locator('[data-ds101="6"] .ds101-result')).to_contain_text("Estimated: 10.0%")
            self.assertFalse(errors, errors)
            browser.close()

    def test_ds101_regression_thumbnail_motion_and_layout(self):
        port = urlsplit(self.live_server_url).port
        url = f"http://{HOST}:{port}/fields/data-science/"
        with sync_playwright() as p:
            browser = p.chromium.launch(args=[f"--host-resolver-rules=MAP {HOST} 127.0.0.1", "--no-proxy-server"])
            context = browser.new_context(viewport={"width":1280, "height":850}, reduced_motion="no-preference")
            context.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            page = context.new_page()
            page.goto(url, wait_until="domcontentloaded")
            cdf = page.locator("[data-course-card]").filter(has=page.locator('a[href="/learn/common-data-foundations/"]'))
            ds101 = page.locator("[data-course-card]").filter(has=page.locator('a[href="/learn/ds101/"]'))
            expect(cdf.locator(".cl-trend")).to_have_count(1)
            expect(cdf.locator(".cl-ds101-regression")).to_have_count(0)
            expect(ds101.locator(".cl-ds101-regression circle")).to_have_count(35)
            expect(ds101.locator(".cl-trend")).to_have_count(0)
            expect(ds101.locator(".cl-course-art")).to_have_css("height", "132px")
            expect(cdf.locator(".cl-course-art")).to_have_css("height", "132px")
            ds101.hover()
            expect(ds101.locator(".cl-regression-fit")).to_have_css("animation-name", "cl-regression-sweep")
            expect(ds101.locator(".cl-regression-points")).to_have_css("animation-name", "cl-regression-reveal")
            page.emulate_media(reduced_motion="reduce")
            expect(ds101.locator(".cl-regression-fit")).to_have_css("animation-name", "none")
            expect(ds101.locator(".cl-regression-points")).to_have_css("animation-name", "none")
            page.set_viewport_size({"width":360, "height":800})
            expect(ds101.locator(".cl-ds101-regression")).to_be_visible()
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),360)
            browser.close()

    def test_ds101_protected_competency_runtime_and_submission(self):
        from django.contrib.auth import get_user_model
        from learning.ds101_competency import catalogue, option_order, LESSON_KEY
        from learning.models import LessonSubmission
        user = get_user_model().objects.create_superuser(username="ds101-browser-learner")
        self.client.force_login(user)
        revision, data = catalogue()
        from learning.ds101_competency import practice_version
        from learning.models import FoundationPracticeAttempt
        m02_revision, _ = catalogue(2)
        FoundationPracticeAttempt.objects.create(user=user,version=practice_version(m02_revision,2),unit="module-02",answers={},correct=30,total=30)
        port = urlsplit(self.live_server_url).port
        origin = f"http://{HOST}:{port}"
        with sync_playwright() as p:
            browser = p.chromium.launch(args=[f"--host-resolver-rules=MAP {HOST} 127.0.0.1", "--no-proxy-server"])
            context = browser.new_context(viewport={"width":390,"height":844},reduced_motion="reduce")
            # StaticLiveServer uses HTTP on the canonical test hostname. Provide only the
            # secure-context UUID API for this harness, using real random bytes; the runtime
            # iframe, isolation and tests remain genuine. Production uses HTTPS.
            context.add_init_script("""if (typeof crypto.randomUUID !== 'function') {
                Object.defineProperty(crypto, 'randomUUID', {value: () => {
                    const b=crypto.getRandomValues(new Uint8Array(16));
                    b[6]=(b[6]&15)|64;b[8]=(b[8]&63)|128;
                    const h=Array.from(b,x=>x.toString(16).padStart(2,'0')).join('');
                    return h.slice(0,8)+'-'+h.slice(8,12)+'-'+h.slice(12,16)+'-'+h.slice(16,20)+'-'+h.slice(20);
                }});
            }""")
            context.add_cookies([{"name":k,"value":m.value,"url":origin} for k,m in self.client.cookies.items()])
            context.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(origin+"/learn/ds101/competency/practice/",wait_until="domcontentloaded")
            expect(page.locator(".ds101-question")).to_have_count(25)
            for q in data["questions"]:
                value = option_order(user,revision,q["id"]).index(q["answer"])
                page.locator(f'input[name="{q["id"]}"][value="{value}"]').check()
            page.get_by_role("button",name="Check practice").click()
            expect(page.get_by_text("Latest: 25/25")).to_be_visible()
            page.goto(origin+"/learn/ds101/competency/lab002/",wait_until="domcontentloaded")
            code = "def inventory(stock,demand,order):\n    h=max(0,demand-stock-order)\n    e=max(0,stock+order-demand)\n    return [h,e,15*h+5*e,max(0,demand-stock)]"
            page.locator("#ds101-code").fill(code)
            panel = page.locator("[data-python-studio]")
            self.assertTrue(page.evaluate("typeof crypto.randomUUID === 'function'"))
            panel.locator("[data-python-test]").click()
            try:
                expect(panel.locator("[data-python-results]")).to_contain_text("2 / 2 passed",timeout=190000)
            except AssertionError as error:
                self.fail(f"{error}\nRuntime status: {panel.locator('[data-python-status]').inner_text()}\nTerminal: {panel.locator('[data-python-output]').inner_text()}\nPage errors: {errors}")
            page.locator("#ds101-findings").fill("Synthetic scenarios; no purchase cost.")
            page.locator("#ds101-evidence").fill("https://github.com/example/synthetic")
            page.get_by_role("button",name="Save draft").click()
            expect(page.locator("#ds101-code")).to_have_value(code)
            page.get_by_role("button",name="Submit for review").click()
            expect(page.get_by_text("Submitted and locked for independent review.")).to_be_visible()
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),390)
            page.goto(origin+"/learn/ds101/competency/assessment/",wait_until="domcontentloaded")
            expect(page.get_by_text("Requires 20/25 in practice",exact=False)).to_be_visible()

            # Exercise the real SQLite interpreter in the same authenticated context.
            page.goto(origin+"/learn/ds101/module-02/competency/lab002/",wait_until="domcontentloaded")
            page.locator("#ds101-code").fill("SELECT c.id,COUNT(o.id) FROM clients c LEFT JOIN orders o ON c.id=o.client_id GROUP BY c.id ORDER BY c.id")
            sql_panel=page.locator("[data-eng-studio]")
            sql_panel.locator("[data-eng-test]").click()
            expect(sql_panel.locator("[data-eng-results]")).to_contain_text("1 / 1 passed",timeout=190000)
            browser.close()
        self.assertFalse(LessonSubmission.objects.get(user=user,lesson_key=LESSON_KEY,activity_key="lab002").grades.exists())

    def test_ds101_sql_public_query_comparisons(self):
        from learning.ds101 import lessons
        port = urlsplit(self.live_server_url).port
        origin = f"http://{HOST}:{port}"
        with sync_playwright() as p:
            browser = p.chromium.launch(args=[f"--host-resolver-rules=MAP {HOST} 127.0.0.1","--no-proxy-server"])
            page = browser.new_page(viewport={"width":360,"height":800},reduced_motion="reduce")
            errors = []
            page.on("pageerror",lambda error: errors.append(str(error)))
            for row in lessons(2):
                page.goto(origin+"/learn/ds101/lesson/"+row["key"]+"/",wait_until="domcontentloaded")
                cards = page.locator("[data-ds101-sql]")
                expect(cards).to_have_count(2)
                for card,chunk in zip(cards.all(),[c for c in row["chunks"] if "demo" in c],strict=True):
                    for index,choice in enumerate(chunk["demo"]["choices"]):
                        card.locator("select").select_option(str(index))
                        expect(card.locator("svg[data-sql-visual]")).to_be_visible()
                        expect(card.locator("tbody tr")).to_have_count(len(choice["rows"]))
                        expect(card.locator("[role=status]")).to_contain_text(str(len(choice["rows"]))+" result rows")
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),360)
            self.assertFalse(errors,errors)
            browser.close()

    def test_ds101_algorithm_visual_steps(self):
        from learning.ds101 import lessons
        port=urlsplit(self.live_server_url).port
        origin=f"http://{HOST}:{port}"
        with sync_playwright() as p:
            browser=p.chromium.launch(args=[f"--host-resolver-rules=MAP {HOST} 127.0.0.1","--no-proxy-server"])
            page=browser.new_page(viewport={"width":360,"height":800},reduced_motion="reduce")
            errors=[]
            page.on("pageerror",lambda error:errors.append(str(error)))
            for row in lessons(3):
                page.goto(origin+"/learn/ds101/lesson/"+row["key"]+"/",wait_until="domcontentloaded")
                apps=page.locator("[data-ds101-application]")
                expect(apps).to_have_count(sum("application" in c for c in row["chunks"]))
                expect(apps.first).to_be_visible()
                demos=[c["algorithm"] for c in row["chunks"] if "algorithm" in c]
                cards=page.locator("[data-ds101-algorithm]")
                expect(cards).to_have_count(len(demos))
                for card,data in zip(cards.all(),demos,strict=True):
                    for i,state in enumerate(data["states"]):
                        card.locator("select").select_option(str(i))
                        expect(card.locator("svg[data-algorithm-visual]")).to_be_visible()
                        expect(card.locator("[role=status]")).to_contain_text(state["note"])
                    card.get_by_role("button",name="Reset",exact=True).click()
                    expect(card.locator("select")).to_have_value("0")
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),360)
            self.assertFalse(errors,errors)
            browser.close()

    def test_ds101_linear_algebra_visuals(self):
        from learning.ds101 import lessons
        port=urlsplit(self.live_server_url).port
        origin=f"http://{HOST}:{port}"
        with sync_playwright() as p:
            browser=p.chromium.launch(args=[f"--host-resolver-rules=MAP {HOST} 127.0.0.1","--no-proxy-server"])
            page=browser.new_page(viewport={"width":360,"height":800},reduced_motion="reduce")
            errors=[]
            page.on("pageerror",lambda error:errors.append(str(error)))
            for row in lessons(4):
                page.goto(origin+"/learn/ds101/lesson/"+row["key"]+"/",wait_until="domcontentloaded")
                demos=[c["linear"] for c in row["chunks"] if "linear" in c]
                cards=page.locator("[data-ds101-linear]")
                expect(cards).to_have_count(len(demos))
                expect(page.locator("[data-ds101-application]")).to_have_count(sum("application" in c for c in row["chunks"]))
                for card,data in zip(cards.all(),demos,strict=True):
                    expect(card.locator("svg[data-linear-visual]")).to_be_visible()
                    first=data["controls"][0]
                    if first.get("options"):
                        card.locator("select").first.select_option(first["options"][-1])
                    else:
                        card.locator("input[type=range]").first.fill(str(first["max"]))
                    expect(card.locator("tbody tr").first).to_be_visible()
                    card.get_by_role("button",name="Reset",exact=True).click()
                    expect(card.locator("svg[data-linear-visual]")).to_be_visible()
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),360)
            self.assertFalse(errors,errors)
            browser.close()

    def test_ds101_calculus_visuals(self):
        from learning.ds101 import lessons
        port=urlsplit(self.live_server_url).port
        origin=f"http://{HOST}:{port}"
        with sync_playwright() as p:
            browser=p.chromium.launch(args=[f"--host-resolver-rules=MAP {HOST} 127.0.0.1","--no-proxy-server"])
            page=browser.new_page(viewport={"width":360,"height":800},reduced_motion="reduce")
            errors=[]
            page.on("pageerror",lambda error:errors.append(str(error)))
            for row in lessons(5):
                page.goto(origin+"/learn/ds101/lesson/"+row["key"]+"/",wait_until="domcontentloaded")
                demos=[c["calculus"] for c in row["chunks"] if "calculus" in c]
                cards=page.locator("[data-ds101-calculus]")
                expect(cards).to_have_count(len(demos))
                for card,data in zip(cards.all(),demos,strict=True):
                    for i,state in enumerate(data["states"]):
                        card.locator("select").select_option(str(i))
                        expect(card.locator("svg[data-calculus-visual]")).to_be_visible()
                        expect(card.locator("[role=status]")).to_have_text(state["note"])
                        expect(card.locator("tbody tr")).to_have_count(len(state["metrics"]))
                    card.get_by_role("button",name="Reset",exact=True).click()
                    expect(card.locator("select")).to_have_value("0")
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),360)
            self.assertFalse(errors,errors)
            browser.close()

    def test_ds101_probability_visuals(self):
        from learning.ds101 import lessons
        port=urlsplit(self.live_server_url).port
        origin=f"http://{HOST}:{port}"
        with sync_playwright() as p:
            browser=p.chromium.launch(args=[f"--host-resolver-rules=MAP {HOST} 127.0.0.1","--no-proxy-server"])
            page=browser.new_page(viewport={"width":360,"height":800},reduced_motion="reduce")
            errors=[]
            page.on("pageerror",lambda error:errors.append(str(error)))
            for row in lessons(6):
                page.goto(origin+"/learn/ds101/lesson/"+row["key"]+"/",wait_until="domcontentloaded")
                demos=[c["probability"] for c in row["chunks"] if "probability" in c]
                cards=page.locator("[data-ds101-probability]")
                expect(cards).to_have_count(len(demos))
                expect(page.locator("[data-ds101-application]")).to_have_count(sum("application" in c for c in row["chunks"]))
                for card,data in zip(cards.all(),demos,strict=True):
                    expect(card.locator("svg[data-probability-visual]")).to_be_visible()
                    for i,control in enumerate(data["controls"]):
                        field=card.locator("label").nth(i).locator("input,select")
                        if control.get("options"):
                            field.select_option(control["options"][-1])
                        else:
                            field.fill(str(control["max"]))
                        expect(card.locator("tbody tr").first).to_be_visible()
                    if data["id"]=="prob-monte":
                        card.get_by_role("button",name="Run another simulation").click()
                    card.get_by_role("button",name="Reset",exact=True).click()
                    expect(card.locator("svg[data-probability-visual]")).to_be_visible()
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),360)
            self.assertFalse(errors,errors)
            browser.close()

    def test_ds101_complete_mobile_and_offline_teaching(self):
        from learning.ds101 import lessons
        origin=f"http://{HOST}:{urlsplit(self.live_server_url).port}"
        selectors="[data-ds101],[data-ds101-sql],[data-ds101-algorithm],[data-ds101-linear],[data-ds101-calculus],[data-ds101-probability]"
        with sync_playwright() as p:
            browser=p.chromium.launch(args=[f"--host-resolver-rules=MAP {HOST} 127.0.0.1","--no-proxy-server"])
            ctx=browser.new_context(viewport={"width":360,"height":800},reduced_motion="reduce")
            ctx.route("https://**/*",lambda route:route.abort())
            page=ctx.new_page()
            errors=[]
            page.on("pageerror",lambda error:errors.append(str(error)))
            static=browser.new_context(java_script_enabled=False,viewport={"width":360,"height":800},reduced_motion="reduce")
            static.route("https://**/*",lambda route:route.abort())
            offline=static.new_page()
            total=0
            for module in range(1,7):
                for row in lessons(module):
                    url=origin+"/learn/ds101/lesson/"+row["key"]+"/"
                    page.goto(url,wait_until="domcontentloaded")
                    cards=page.locator(selectors)
                    expected=sum(any(c.get(k) for k in ("simulation","demo","algorithm","linear","calculus","probability")) for c in row["chunks"])
                    expect(cards).to_have_count(expected)
                    for card in cards.all():
                        expect(card).to_be_visible()
                        self.assertTrue(card.get_attribute("aria-label"))
                        for control in card.locator("input[type=range],select").all():
                            if not control.is_visible(): continue
                            if control.evaluate("(el)=>el.tagName==='SELECT'"):
                                choices=control.locator("option")
                                control.select_option(choices.last.get_attribute("value") or choices.last.inner_text())
                            else:
                                control.fill(control.get_attribute("max"))
                            expect(card).to_be_visible()
                        total+=1
                    self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),360, f"Interactive layout: {row['key']}")
                    offline.goto(url,wait_until="load")
                    # DOMContentLoaded does not await stylesheets when scripts are disabled.
                    # Measure the fully loaded static layout, not a partially styled document.
                    self.assertTrue(offline.evaluate("""() => [...document.styleSheets].some(s => s.href && s.href.endsWith('/learning/ds101.css'))"""), "DS101 stylesheet must load")
                    expect(offline.get_by_text("Worked industry investigation",exact=False).first).to_be_visible()
                    expect(offline.locator(selectors)).to_have_count(expected)
                    width=offline.evaluate("document.documentElement.scrollWidth")
                    if width>360:
                        offenders=offline.evaluate("""() => Array.from(document.querySelectorAll('body *')).filter(e => {
                            const r=e.getBoundingClientRect(); return r.width>0 && r.right>window.innerWidth+1 &&
                                !e.closest('pre,table,.bih-display-math,.ds101-simulation');
                        }).slice(0,20).map(e => ({tag:e.tagName, cls:String(e.className), right:Math.round(e.getBoundingClientRect().right)}))""")
                        self.fail(f"No-JavaScript layout: {row['key']}: {width}px; overflowing elements: {offenders}")
            self.assertEqual(total,74)
            self.assertFalse(errors,errors)
            browser.close()
