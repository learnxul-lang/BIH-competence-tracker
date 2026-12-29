"""Real-browser smoke coverage for every FED101 lesson and the local preview."""
import re
from urllib.parse import urlsplit
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings
from playwright.sync_api import sync_playwright, expect
from .fed101 import catalogue
from .fed101_teaching import teaching_catalogue
from .fed101_clarity import clarity_catalogue
from .fed101_studio_v23 import interactive_catalogue
from .fed101_html_studio import studio_catalogue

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
            teaching = teaching_catalogue()["units"]
            clarity = clarity_catalogue()["units"]
            for row in catalogue()["units"]:
                with self.subTest(unit=row["code"]):
                    page.goto(base + "/learn/fed101/lesson/" + row["slug"] + "/",wait_until="domcontentloaded")
                    expect(page.get_by_role("heading",name=row["title"],exact=True)).to_be_visible()
                    # Icons only explain flow nodes or the actual exercise.
                    # Keep prose, navigation, headings and the layout/tree data clean.
                    expect(page.locator(".fed-symbol-terms dt .fed-symbol")).to_have_count(0)
                    expect(page.locator(".fed-v23-jumps .fed-symbol, .fed-v23-stage > h2 .fed-symbol")).to_have_count(0)
                    visuals = page.locator("[data-clarity-visual]")
                    expect(visuals).to_have_count(2)
                    expect(visuals.locator("h2 .fed-symbol, .fed-clarity-tree .fed-symbol, .fed-clarity-region .fed-symbol, .fed-clarity-bars .fed-symbol, .fed-clarity-table .fed-symbol")).to_have_count(0)
                    icons = page.locator(".fed-clarity-flow .fed-symbol:visible, .fed-v23-network .fed-symbol:visible, .fed-v23-git-grid .fed-symbol:visible")
                    self.assertTrue(icons.evaluate_all("""icons => icons.every(icon => {
                        const use = icon.querySelector('use');
                        return use && document.querySelector(use.getAttribute('href')) &&
                            use.getBBox().width > 0 && use.getBBox().height > 0;
                    })"""))
                    if row["code"] == "W00":
                        expect(page.locator('.fed-clarity-flow [data-fed-symbol="browser"]')).to_be_visible()
                        expect(page.locator('.fed-clarity-flow [data-fed-symbol="server"]')).to_be_visible()
                        expect(page.locator('.fed-clarity-flow [data-fed-symbol="dns"]')).to_be_visible()
                    expect(visuals.nth(0).locator("[data-clarity-state]")).to_be_visible()
                    comparison = visuals.nth(1)
                    choice = comparison.locator("[data-clarity-choice]")
                    expect(choice).to_be_visible()
                    states = comparison.locator("[data-clarity-state]")
                    definitions = clarity[row["code"]]["visuals"][1]["states"]
                    expect(states).to_have_count(len(definitions))
                    for index, state in enumerate(definitions):
                        choice.select_option(str(index))
                        expect(states.nth(index)).to_be_visible()
                        expect(states.nth(index).locator(".fed-clarity-explanation")).to_have_text(state["explanation"])
                        for other in range(len(definitions)):
                            if other != index:
                                expect(states.nth(other)).to_be_hidden()
                    page.locator("[data-fed-extra-visual] > summary").click()
                    visual = teaching[row["code"]]["visual"]
                    model = page.locator("[data-fed-visual]")
                    expect(model.locator("[data-fed-interactive]")).to_be_visible()
                    result = model.locator("[data-fed-model-result]")
                    if visual["kind"] == "scenario":
                        model.locator("#fed-scenario").select_option("1")
                        expect(result).to_have_text(visual["states"][1]["explanation"])
                        expect(model.locator("[data-fed-nodes] > div")).to_have_count(len(visual["states"][1]["nodes"]))
                    elif visual["kind"] == "form":
                        model.locator("#fed-validate").click()
                        expect(result).to_have_text("Invalid: email is required.")
                        model.locator("#fed-example-email").fill("invalid")
                        model.locator("#fed-validate").click()
                        expect(result).to_contain_text("email-shaped")
                        model.locator("#fed-example-email").fill("learner@example.test")
                        model.locator("#fed-validate").click()
                        expect(result).to_contain_text("consent is required")
                        model.locator("#fed-example-consent").check()
                        model.locator("#fed-validate").click()
                        expect(result).to_contain_text("Nothing was submitted")
                    elif visual["kind"] == "box":
                        expect(result).to_have_text("Content width: 200px · Border-box width: 236px")
                        model.locator("#fed-box-sizing").select_option("border-box")
                        expect(result).to_have_text("Content width: 164px · Border-box width: 200px")
                    elif visual["kind"] == "layout":
                        expect(result).to_have_text("1 track fits at 320px")
                        model.locator("#fed-layout-width").focus()
                        page.keyboard.press("Home")
                        for _ in range(32):
                            page.keyboard.press("ArrowRight")
                        expect(result).to_have_text("3 tracks fit at 600px")
                    elif visual["kind"] == "logic":
                        expect(result).to_have_text("Session fee: R150")
                        model.locator("#fed-raw-sessions").fill("")
                        expect(result).to_have_text("No calculation performed.")
                        model.locator("#fed-raw-sessions").fill("2.5")
                        expect(result).to_have_text("No calculation performed.")
                    elif visual["kind"] == "search":
                        model.locator("#fed-directory-query").fill("CSS")
                        model.locator("#fed-directory-category").select_option("Style")
                        expect(result).to_have_text("2 matching courses")
                        model.locator("#fed-directory-query").fill("unknown")
                        expect(result).to_have_text("0 matching courses")
                    page.locator("[data-fed-advanced-editor] > summary").click()
                    page.get_by_role("button",name="Run preview").click()
                    expect(page.locator("[data-fed-status]")).to_contain_text("Preview running")
                    frame=page.frame_locator('iframe[title="Local HTML, CSS and JavaScript preview"]')
                    expect(frame.locator("#fed-preview-root").locator(":scope > *").first).to_be_visible()
                    expect(page.locator('iframe[title="Local HTML, CSS and JavaScript preview"]')).to_have_attribute("sandbox","allow-scripts")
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
            for row in catalogue()["units"]:
                page.goto(base + "/learn/fed101/lesson/" + row["slug"] + "/",wait_until="domcontentloaded")
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),320, row["code"])
                page.locator("[data-fed-extra-visual] > summary").click()
                expect(page.locator("[data-fed-interactive]")).to_be_visible()
                comparison = page.locator("[data-clarity-visual]").nth(1)
                comparison.locator("[data-clarity-choice]").select_option(str(len(clarity[row["code"]]["visuals"][1]["states"]) - 1))
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 320, row["code"])
            page.goto(base + "/learn/fed101/",wait_until="domcontentloaded")
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),320)
            contents = page.get_by_role("button", name="Course contents")
            expect(contents).to_be_visible()
            contents.focus()
            page.keyboard.press("Enter")
            dialog = page.get_by_role("dialog", name="Course contents")
            expect(dialog).to_be_visible()
            expect(dialog.locator("[data-course-module]")).to_have_count(6)
            expect(dialog.locator("a[aria-current=page]")).to_have_text("Course overview")
            page.keyboard.press("Escape")
            expect(dialog).not_to_be_visible()
            expect(contents).to_be_focused()
            self.assertEqual(errors,[])
            browser.close()

    def test_shared_classroom_navigation_and_reading_controls(self):
        port = urlsplit(self.live_server_url).port
        base = f"http://{HOST}:{port}"
        with sync_playwright() as p:
            browser = p.chromium.launch(args=[f"--host-resolver-rules=MAP {HOST} 127.0.0.1", "--no-proxy-server"])
            page = browser.new_page(viewport={"width":1280,"height":880})
            page.goto(base + "/learn/fed101/lesson/html-foundations/",wait_until="domcontentloaded")
            expect(page.locator("body")).to_have_class(re.compile("public-classroom-v13.*pc-icon-nav-ready"))
            expect(page.locator("header[data-pc-lesson-heading] h1")).to_have_text("HTML foundations")
            expect(page.locator(".fv-sidebar")).not_to_be_visible()
            contents = page.get_by_role("button", name="Course contents")
            contents.click()
            dialog = page.get_by_role("dialog", name="Course contents")
            expect(dialog.locator("[data-course-module]")).to_have_count(6)
            expect(dialog.locator("[data-course-module='01']")).to_have_attribute("open", "")
            expect(dialog.locator("a[aria-current=page]")).to_have_text("HTML foundations")
            dialog.get_by_role("link", name="Semantic HTML").click()
            expect(page.locator("header[data-pc-lesson-heading] h1")).to_have_text("Semantic HTML")
            expect(page.get_by_role("navigation", name="Lesson navigation").get_by_role("link",name=re.compile("HTML foundations"))).to_be_visible()

            focus = page.get_by_role("button", name="Focus mode")
            focus.click()
            expect(page.locator("body")).to_have_class(re.compile("pc-focused"))
            page.keyboard.press("Escape")
            expect(focus).to_have_attribute("aria-pressed", "false")
            reading = page.get_by_role("button", name="Reading preferences")
            reading.click()
            preferences = page.get_by_role("dialog", name="Reading preferences")
            preferences.get_by_role("radio", name="Dark").check()
            expect(page.locator("body")).to_have_attribute("data-rp-theme", "dark")
            preferences.locator("[data-rp-preset]").select_option("developer")
            expect(page.locator("body")).to_have_attribute("data-rp-width", "wide")
            preferences.get_by_role("button", name="Done").click()
            page.reload(wait_until="domcontentloaded")
            expect(page.locator("body")).to_have_attribute("data-rp-theme", "dark")
            expect(page.locator("body")).to_have_attribute("data-rp-width", "wide")
            expect(page.locator("[data-html-studio]")).to_be_visible()
            expect(page.locator("[data-studio-status]")).to_contain_text("Preview updated locally.")
            reading.click()
            preferences.get_by_role("button", name="Restore defaults").click()
            expect(page.locator("body")).to_have_attribute("data-rp-theme", "light")
            preferences.get_by_role("button", name="Done").click()

            page.set_viewport_size({"width":320,"height":780})
            contents.click()
            expect(dialog.locator("a[aria-current=page]")).to_have_text("Semantic HTML")
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 320)
            dialog.get_by_role("button", name="Close course contents").click()
            expect(contents).to_be_focused()
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 320)

            fallback = browser.new_page(java_script_enabled=False, viewport={"width":320,"height":780})
            fallback.goto(base + "/learn/fed101/lesson/html-foundations/")
            expect(fallback.locator(".fv-sidebar")).to_be_visible()
            expect(fallback.locator(".fv-sidebar a[aria-current=page]")).to_have_text("HTML foundations")
            expect(fallback.get_by_role("button",name="Course contents")).not_to_be_visible()
            expect(fallback.locator("[data-clarity-controls]")).to_be_hidden()
            for state in fallback.locator("[data-clarity-state]").all():
                expect(state).to_be_visible()
            self.assertLessEqual(fallback.evaluate("document.documentElement.scrollWidth"),320)
            browser.close()

    def test_live_html_studio_experiments_and_safety(self):
        port=urlsplit(self.live_server_url).port
        base=f"http://{HOST}:{port}"
        with sync_playwright() as p:
            browser=p.chromium.launch(args=[f"--host-resolver-rules=MAP {HOST} 127.0.0.1","--no-proxy-server"])
            page=browser.new_page(viewport={"width":1280,"height":880})
            errors=[]
            attempted=[]
            page.on("pageerror",lambda error:errors.append(str(error)))
            def forbidden(route):
                attempted.append(route.request.url)
                route.abort()
            page.route("**/studio-never-load*",forbidden)
            units=studio_catalogue()["units"]
            for row in [r for r in catalogue()["units"] if r["module"]=="01"]:
                with self.subTest(code=row["code"]):
                    page.goto(base+"/learn/fed101/lesson/"+row["slug"]+"/", wait_until="domcontentloaded")
                    studio=page.locator("[data-html-studio]")
                    iframe=studio.locator("[data-studio-frame]")
                    frame=page.frame_locator('iframe[title="Live HTML Studio preview"]')
                    expect(iframe).to_have_attribute("sandbox","allow-scripts")
                    expect(studio.locator("[data-studio-status]")).to_have_text("Preview updated locally.")
                    for index,experiment in enumerate(units[row["code"]]["experiments"]):
                        studio.locator("#fed-studio-experiment").select_option(str(index))
                        title=re.search(r"<title>(.*?)</title>",experiment["source"]).group(1)
                        expect(studio.locator("[data-studio-tab-title]")).to_have_text(title)
                        expect(frame.locator("h1")).to_be_visible()
                        expect(studio.locator("[data-studio-task]")).to_have_text(experiment["task"])
                    if row["code"]=="H01":
                        studio.locator("#fed-studio-experiment").select_option("0")
                        source=studio.locator("#fed-studio-source")
                        source.fill('<!DOCTYPE html><html lang="en"><head><title>My live page</title></head><body><main><h1>Changed live</h1><p>My paragraph</p></main></body></html>')
                        expect(frame.locator("h1")).to_have_text("Changed live")
                        expect(studio.locator("[data-studio-tab-title]")).to_have_text("My live page")
                        studio.locator('[data-studio-panel="tree"]').click()
                        node=studio.get_by_role("button",name="<h1>",exact=True)
                        node.click()
                        expect(node).to_have_attribute("aria-pressed","true")
                        expect(frame.locator("h1")).to_have_css("outline-style","solid")
                        studio.locator("[data-studio-auto]").uncheck()
                        source.fill("<h1>Manual mode</h1>")
                        expect(frame.locator("h1")).to_have_text("Changed live")
                        studio.get_by_role("button",name="Run HTML").click()
                        expect(frame.locator("h1")).to_have_text("Manual mode")
                        studio.locator("[data-studio-auto]").check()
                        studio.locator('[data-studio-width="320"]').click()
                        expect(iframe).to_have_css("width","320px")
                        studio.locator('[data-studio-width="768"]').click()
                        expect(iframe).to_have_css("width","768px")
                        source.fill('<h1>Safe preview</h1><script>document.body.dataset.executed="yes"</script>'
                                    '<img src="https://example.invalid/studio-never-load-image" onerror="document.body.dataset.executed=1">'
                                    '<iframe src="https://example.invalid/studio-never-load-frame"></iframe>'
                                    '<meta http-equiv="refresh" content="0;url=https://example.invalid/studio-never-load-meta">'
                                    '<a href="https://example.invalid/studio-never-load-link">External link</a>')
                        expect(frame.locator("h1")).to_have_text("Safe preview")
                        expect(frame.locator("body")).not_to_have_attribute("data-executed","yes")
                        expect(frame.locator("iframe")).to_have_count(0)
                        expect(frame.locator("img")).not_to_have_attribute("src","https://example.invalid/studio-never-load-image")
                        expect(studio.locator("[data-studio-notice]")).to_contain_text("restricted")
                        studio.get_by_role("button",name="Reset example").click()
                        expect(frame.locator("h1")).to_have_text("Hello, BIH!")
                    if row["code"]=="H03":
                        studio.locator("#fed-studio-experiment").select_option("0")
                        frame.get_by_role("button",name="Check form").click()
                        expect(studio.locator("[data-studio-feedback]")).to_contain_text("blocked")
                        frame.locator("#mail").fill("not-an-email")
                        frame.get_by_role("button",name="Check form").click()
                        expect(studio.locator("[data-studio-feedback]")).to_contain_text("blocked")
                        frame.locator("#mail").fill("learner@example.test")
                        frame.get_by_role("button",name="Check form").click()
                        expect(studio.locator("[data-studio-feedback]")).to_contain_text("nothing submitted")
                        studio.locator('[data-studio-panel="forms"]').click()
                        expect(studio.locator("[data-studio-inspector]")).to_contain_text("Browser constraints satisfied")
                    if row["code"]=="H05":
                        studio.locator("#fed-studio-source").fill('<html lang="en"><head><title>My search title</title><meta name="description" content="An original lesson description"></head><body><h1>Visible page</h1></body></html>')
                        expect(studio.locator("[data-studio-tab-title]")).to_have_text("My search title")
                        studio.locator('[data-studio-panel="metadata"]').click()
                        expect(studio.locator("[data-studio-inspector]")).to_contain_text("An original lesson description")
                    if row["code"]=="H06":
                        studio.locator("#fed-studio-experiment").select_option("0")
                        frame.get_by_text("Evidence checklist",exact=True).click()
                        expect(frame.get_by_text("Semantic structure",exact=True)).to_be_visible()
                    page.set_viewport_size({"width":320,"height":780})
                    self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),320,row["code"])
                    studio.locator('[data-studio-width="768"]').click()
                    self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),320,row["code"])
                    page.set_viewport_size({"width":1280,"height":880})
            self.assertEqual(attempted,[])
            self.assertEqual(errors,[])
            browser.close()


    def test_v23_studios_predictions_and_models(self):
        port = urlsplit(self.live_server_url).port
        base = f"http://{HOST}:{port}"
        data = interactive_catalogue()["units"]
        with sync_playwright() as p:
            browser = p.chromium.launch(args=[f"--host-resolver-rules=MAP {HOST} 127.0.0.1","--no-proxy-server"])
            page = browser.new_page(viewport={"width":1280,"height":880})
            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))
            for row in catalogue()["units"]:
                with self.subTest(code=row["code"]):
                    page.goto(base + "/learn/fed101/lesson/" + row["slug"] + "/", wait_until="domcontentloaded")
                    unit = data[row["code"]]
                    prediction = page.locator("[data-v23-prediction]")
                    prediction.locator("[data-v23-check]").click()
                    expect(prediction.locator("[data-v23-prediction-feedback]")).to_contain_text("Choose an answer")
                    prediction.locator("input").nth(unit["prediction"]["correct"]).check()
                    prediction.locator("[data-v23-check]").click()
                    expect(prediction.locator("[data-v23-prediction-feedback]")).to_contain_text("Correct!")
                    model = page.locator("[data-v23-studio]")
                    if "studio" in unit:
                        css = unit["studio"]["mode"] == "css"
                        for i, exp in enumerate(unit["studio"]["experiments"]):
                            model.locator("#fed-v23-experiment").select_option(str(i))
                            if not css:
                                model.locator("[data-v23-run]").click()
                            expect(model.locator("[data-v23-status]")).to_contain_text("updated locally" if css else "running locally")
                            expect(model.locator("iframe")).to_have_attribute("sandbox","allow-scripts")
                            title = "Live CSS Studio preview" if css else "JavaScript Studio local preview"
                            frame = page.frame_locator(f'iframe[title="{title}"]')
                            expect(frame.locator("body").locator(":scope > *").first).to_be_visible()
                            if css and row["code"] == "C01" and i == 0:
                                expect(model.locator('[data-v23-measure="borderBox"]')).to_have_text("236px")
                                model.locator('[data-v23-variable="--sizing"]').select_option("border-box")
                                expect(model.locator('[data-v23-measure="borderBox"]')).to_have_text("200px")
                                model.locator("#fed-v23-css").fill("#demo-target { width: 140px; padding: 10px; box-sizing: border-box; }")
                                expect(model.locator('[data-v23-measure="borderBox"]')).to_have_text("140px")
                                model.locator("[data-v23-reset]").click()
                                expect(model.locator('[data-v23-measure="borderBox"]')).to_have_text("236px")
                            if row["code"] == "J05" and i == 0:
                                for value, message in (("success", "Loaded"), ("empty", "No courses found"), ("error", "Unable to load. Try again.")):
                                    frame.locator("#mode").select_option(value)
                                    frame.locator("#load").click()
                                    expect(frame.locator("#status")).to_have_text(message)
                                    expect(frame.locator("#load")).to_be_enabled()
                                    expect(model.locator("[data-v23-trace]")).to_contain_text(message)
                            if row["code"] == "J01" and i == 1:
                                expect(model.locator("[data-v23-console]")).to_contain_text("23")
                                expect(model.locator("[data-v23-trace]")).to_contain_text("5")
                                model.locator("#fed-v23-js").fill("const invalid = ;")
                                model.locator("[data-v23-run]").click()
                                expect(model.locator("[data-v23-status]")).to_contain_text("JavaScript error")
                                expect(model.locator("[data-v23-console]")).to_contain_text("[error]")
                                model.locator("[data-v23-reset]").click()
                                model.locator("[data-v23-run]").click()
                                expect(model.locator("[data-v23-status]")).to_contain_text("running locally")
                        model.locator('[data-v23-width="768"]').click()
                        page.set_viewport_size({"width":320,"height":780})
                        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),320)
                        page.set_viewport_size({"width":1280,"height":880})
                    elif row["code"] == "W00":
                        activity = page.locator('[data-v23-activity="web"]')
                        activity.locator("#fed-v23-web-result").select_option("404")
                        for _ in range(4):
                            activity.locator("[data-web-next]").click()
                        expect(activity.locator("[data-web-status]")).to_contain_text("not-found")
                    elif row["code"] == "G01":
                        activity = page.locator('[data-v23-activity="git"]')
                        activity.locator("#fed-v23-git-branch").select_option("feature")
                        activity.locator('[data-git-action="edit"]').click()
                        activity.locator('[data-git-action="stage"]').click()
                        activity.locator('[data-git-action="commit"]').click()
                        expect(activity.locator("[data-git-history]")).to_contain_text("feature/course-card")
                        activity.locator('[data-git-action="review"]').click()
                        expect(activity.locator("[data-git-status]")).to_contain_text("Main is unchanged")
                        activity.locator("#fed-v23-git-branch").select_option("main")
                        expect(activity.locator("[data-git-history]")).not_to_contain_text("feature/course-card")
                    elif row["code"] == "P01":
                        activity = page.locator('[data-v23-activity="capstone"]')
                        for check in activity.locator("[data-cap-item]").all():
                            check.check()
                        expect(activity.locator("[data-cap-status]")).to_have_text("6 of 6 milestones checked")
            self.assertEqual(errors, [])
            browser.close()
