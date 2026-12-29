from django.contrib.auth import get_user_model
from django.test import TestCase, SimpleTestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from django.utils.html import escape
from users.models import User_Registration_Table
from . import fed101
from .fed101_teaching import teaching_catalogue
from .fed101_clarity import clarity_catalogue
from .fed101_studio_v23 import interactive_catalogue
from .fed101_html_studio import studio_catalogue
from .templatetags.fed101_symbols import symbol_catalogue
from .models import FoundationPracticeAttempt, LessonSubmission, SubmissionGrade

HOST = "learn.beaconinnovationhub.co.za"


@override_settings(ALLOWED_HOSTS=[HOST, "testserver"], BIH_PUBLIC_LEARNING_ENABLED=True,
                   BIH_FED101_ENABLED=True, BIH_FED101_INDEX=False)
class FED101PublicTests(SimpleTestCase):
    def get(self, name, args=None, **kwargs):
        return self.client.get(reverse("public_learning:" + name, args=args), HTTP_HOST=HOST, **kwargs)

    def test_catalogue_coverage(self):
        data = fed101.catalogue()
        self.assertEqual(len(data["modules"]), 6)
        self.assertEqual(len(data["units"]), 22)
        self.assertEqual(sum("source_level" in row for row in data["units"]), 19)
        version, questions = fed101.practice_catalogue()
        self.assertEqual(version, "fed101-072324bdd9525e6b38a7f3831bac5fc5")
        self.assertEqual(sum(map(len, questions.values())), 88)

    def test_teaching_overlay_coverage(self):
        edition = teaching_catalogue()
        self.assertEqual(edition["teaching_version"], "2.0.0-rc.1")
        self.assertEqual(set(edition["units"]), {row["code"] for row in fed101.catalogue()["units"]})
        self.assertEqual(sum(unit["visual"]["kind"] == "scenario" for unit in edition["units"].values()), 17)
        self.assertEqual({unit["visual"]["kind"] for unit in edition["units"].values()},
                         {"scenario", "form", "box", "layout", "logic", "search"})

    def test_simple_english_and_visual_coverage(self):
        data = clarity_catalogue()
        self.assertEqual(data["version"], "2.2.0-rc.1")
        self.assertEqual(data["assessment_contract"], "1.0.0-rc.1")
        self.assertEqual(set(data["units"]), {row["code"] for row in fed101.catalogue()["units"]})
        self.assertEqual(sum(len(unit["visuals"]) for unit in data["units"].values()), 44)
        self.assertEqual(fed101.practice_catalogue()[0], "fed101-072324bdd9525e6b38a7f3831bac5fc5")
        for row in fed101.catalogue()["units"]:
            with self.subTest(code=row["code"]):
                unit = data["units"][row["code"]]
                self.assertEqual(len(unit["visuals"][0]["states"]), 1)
                self.assertGreaterEqual(len(unit["visuals"][1]["states"]), 2)
                response = self.get("fed101_lesson", [row["slug"]])
                self.assertContains(response, 'data-clarity-visual ', count=2)
                self.assertContains(response, 'data-clarity-choice', count=1)
                self.assertContains(response, 'data-clarity-state=', count=sum(len(v["states"]) for v in unit["visuals"]))
                self.assertContains(response, "Technical reference and extra question")
                self.assertContains(response, escape(unit["summary"]))
                self.assertContains(response, escape(unit["visuals"][1]["states"][-1]["explanation"]))
                self.assertContains(response, "learning/fed101/clarity.js")
                self.assertIn("script-src 'self';", response["Content-Security-Policy"])

    def test_v23_public_interactive_edition(self):
        data = interactive_catalogue()
        self.assertEqual(data["version"], "2.3.0-rc.1")
        self.assertEqual(data["assessment_contract"], "1.0.0-rc.1")
        self.assertEqual(len(data["units"]), 22)
        self.assertEqual(sum(len(u.get("studio", {}).get("experiments", [])) for u in data["units"].values()), 26)
        for row in fed101.catalogue()["units"]:
            with self.subTest(code=row["code"]):
                response = self.get("fed101_lesson", [row["slug"]])
                self.assertContains(response, 'id="fed-understand"')
                self.assertContains(response, 'id="fed-visualise"')
                self.assertContains(response, 'id="fed-experiment"')
                self.assertContains(response, 'id="fed-practise"')
                self.assertContains(response, 'id="fed-competence"')
                self.assertContains(response, "data-v23-prediction")
                self.assertContains(response, escape(data["units"][row["code"]]["idea"]))
                if row["module"] in {"02", "03"}:
                    self.assertContains(response, "CSS Studio" if row["module"] == "02" else "JavaScript Studio")
                    self.assertContains(response, 'id="fed-v23-studio-data"')
                else:
                    self.assertNotContains(response, 'id="fed-v23-studio-data"')
                self.assertNotContains(response, 'name="q0"')
        self.assertEqual(fed101.practice_catalogue()[0], "fed101-072324bdd9525e6b38a7f3831bac5fc5")

    def test_v232_restrained_semantic_symbol_coverage(self):
        from pathlib import Path
        from xml.etree import ElementTree
        data = symbol_catalogue()
        sprite = ElementTree.parse(Path(__file__).with_name("templates") / "fed101" / "symbol_sprite.html")
        ids = {node.attrib["id"] for node in sprite.iter("{http://www.w3.org/2000/svg}symbol")}
        self.assertEqual(ids, {"fed-symbol-" + name for name in data["symbols"]})
        unit_data = clarity_catalogue()["units"]
        for row in fed101.catalogue()["units"]:
            with self.subTest(code=row["code"]):
                unit = unit_data[row["code"]]
                response = self.get("fed101_lesson", [row["slug"]])
                self.assertContains(response, "learning/fed101/visual-symbols.css")
                self.assertContains(response, 'aria-label="Key terms"')
                html = response.content.decode()
                glossary = html.split('aria-label="Key terms"', 1)[1].split("</dl>", 1)[0]
                jumps = html.split('aria-label="Lesson sections"', 1)[1].split("</nav>", 1)[0]
                self.assertNotIn("data-fed-symbol=", glossary)
                self.assertNotIn("data-fed-symbol=", jumps)
                flow_count = 0
                for term in unit["terms"]:
                    self.assertIn(term["term"], data["concepts"])
                for visual in unit["visuals"]:
                    self.assertIn(visual["kind"], data["diagram_types"])
                    index = 1 if visual["kind"] in {"wireframe", "tree"} else 0
                    for state in visual["states"]:
                        for item in state["items"]:
                            label = str(item[index])
                            if visual["kind"] == "table" and label in {"0 / 10", "1 / 0", "5 / 10"}:
                                continue
                            self.assertIn(label, data["concepts"])
                            self.assertIn("fed-symbol-" + data["concepts"][label], ids)
                            if visual["kind"] == "flow":
                                flow_count += 1
                                self.assertContains(response, 'data-fed-symbol="' + data["concepts"][label] + '"')
                code = row["code"]
                # 4 web-model cues; 3 Git stages; at most 2 code/preview cues.
                extra = 4 if code == "W00" else 3 if code == "G01" else 2 if code.startswith("H") else 1 if code.startswith(("C", "J")) else 0
                self.assertContains(response, "data-fed-symbol=", count=flow_count + extra)
                self.assertContains(response, 'data-clarity-visual ', count=2)
        self.assertEqual(fed101.practice_catalogue()[0], "fed101-072324bdd9525e6b38a7f3831bac5fc5")

    def test_v23_runner_policies(self):
        for mode, filename in (("css-studio", "html-studio-runner.js"), ("javascript-studio", "js-studio-runner.js")):
            response = self.client.get(reverse("public_learning:fed101_runner")+"?mode="+mode,HTTP_HOST=HOST)
            self.assertContains(response, filename)
            policy = response["Content-Security-Policy"]
            for directive in ("default-src 'none'", "connect-src 'none'", "frame-src 'none'",
                              "form-action 'none'", "sandbox allow-scripts"):
                self.assertIn(directive, policy)
            self.assertNotIn("allow-same-origin", policy)
            if mode == "css-studio":
                self.assertNotIn("unsafe-eval", policy)
            self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")

    def test_html_studio_catalogue_and_public_scope(self):
        data=studio_catalogue()
        self.assertEqual(data["studio_version"], "2.1.0-rc.1")
        self.assertEqual(set(data["units"]), {f"H{i:02d}" for i in range(1,7)})
        self.assertEqual(sum(len(unit["experiments"]) for unit in data["units"].values()),18)
        for row in fed101.catalogue()["units"]:
            with self.subTest(code=row["code"]):
                response=self.get("fed101_lesson",[row["slug"]])
                if row["module"] == "01":
                    self.assertContains(response,"HTML Studio")
                    self.assertContains(response,'id="fed-html-studio-data"')
                    self.assertContains(response,"Visual inspector")
                    self.assertContains(response,'sandbox="allow-scripts"')
                else:
                    self.assertNotContains(response,'id="fed-html-studio-data"')
        self.assertEqual(fed101.practice_catalogue()[0],"fed101-072324bdd9525e6b38a7f3831bac5fc5")

    def test_html_studio_runner_policy(self):
        response=self.client.get(reverse("public_learning:fed101_runner")+"?mode=html-studio",HTTP_HOST=HOST)
        self.assertContains(response,"html-studio-runner.js")
        policy=response["Content-Security-Policy"]
        for directive in ("default-src 'none'","script-src 'self'","connect-src 'none'",
                          "frame-src 'none'","form-action 'none'","sandbox allow-scripts","img-src data:"):
            self.assertIn(directive,policy)
        self.assertNotIn("unsafe-eval",policy)
        self.assertNotIn("allow-same-origin",policy)
        self.assertEqual(response["X-Robots-Tag"],"noindex, nofollow")

    def test_public_classroom_and_all_lessons(self):
        self.assertContains(self.get("fed101_home"), "22")
        for unit in fed101.catalogue()["units"]:
            with self.subTest(unit=unit["code"]):
                response = self.get("fed101_lesson", [unit["slug"]])
                self.assertContains(response, unit["title"])
                self.assertContains(response, "Run preview")
                self.assertNotContains(response, "Teaching edition 2.0.0-rc.1")
                self.assertContains(response, "Public activities are ungraded.")
                self.assertContains(response, "Worked example")
                self.assertContains(response, "Debugging")
                self.assertContains(response, "Common mistake")
                self.assertContains(response, "Workplace application")
                self.assertContains(response, 'id="fed-teaching-visual"')
                self.assertContains(response, "Show explanation")
                self.assertNotContains(response, 'self-check-grade')
                self.assertContains(response, reverse("public_learning:fed101_lab", args=[unit["slug"]]))
                self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")
                self.assertNotContains(response, 'name="q0"')
        self.assertEqual(self.get("fed101_lesson", ["unknown"]).status_code, 404)
        self.assertEqual(self.client.get(reverse("public_learning:fed101_home")).status_code, 404)

    def test_shared_public_classroom_contract(self):
        for response in (self.get("fed101_home"), self.get("fed101_lesson", ["html-foundations"])):
            self.assertContains(response, "public-classroom-v13")
            self.assertContains(response, 'data-pc-contents-dialog')
            self.assertContains(response, 'data-pc-focus')
            self.assertContains(response, 'data-rp-dialog')
            self.assertContains(response, 'data-course-module=', count=6)
            self.assertContains(response, 'data-pc-lesson-heading')
            self.assertNotContains(response, 'class="course-nav-meta">Learning notes')
            self.assertContains(response, 'data-bl-lesson-nav')
            self.assertContains(response, 'aria-current="page"', count=1)
            self.assertContains(response, 'content="noindex,nofollow"')
            self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")
            self.assertIn("script-src 'self';", response["Content-Security-Policy"])
        lesson = self.get("fed101_lesson", ["html-foundations"])
        self.assertContains(lesson, "Module 01 — HTML")
        self.assertNotContains(lesson, "Learn by building")
        self.assertNotContains(lesson, "Live browser preview")
        self.assertContains(lesson, "Scripts, external resources and form submissions are blocked.")
        self.assertContains(lesson, "How the web works")
        self.assertContains(lesson, "Semantic HTML")

    def test_catalogue_field_mapping_and_flag(self):
        for field in ["front-end", "full-stack"]:
            response = self.client.get(reverse("users:learning_field", args=[field]), HTTP_HOST=HOST)
            self.assertContains(response, fed101.TITLE)
        response = self.client.get(reverse("users:learning_field", args=["data-science"]), HTTP_HOST=HOST)
        self.assertNotContains(response, fed101.TITLE)
        self.assertContains(response, "Common Data Foundations")
        self.assertContains(response, "DS101")

    @override_settings(BIH_FED101_ENABLED=False)
    def test_disabled_course_hidden(self):
        self.assertEqual(self.get("fed101_home").status_code, 404)
        response = self.client.get(reverse("users:learning_field", args=["front-end"]), HTTP_HOST=HOST)
        self.assertNotContains(response, fed101.TITLE)

    def test_runner_is_sandboxed_and_noindex(self):
        response = self.get("fed101_runner")
        self.assertEqual(response.status_code, 200)
        policy = response["Content-Security-Policy"]
        self.assertIn("sandbox allow-scripts", policy)
        self.assertIn("connect-src 'none'", policy)
        self.assertIn("form-action 'none'", policy)
        self.assertNotIn("allow-same-origin", policy)
        self.assertEqual(response["X-Frame-Options"], "SAMEORIGIN")
        self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")


@override_settings(ALLOWED_HOSTS=[HOST, "testserver"], BIH_PUBLIC_LEARNING_ENABLED=True,
                   BIH_FED101_ENABLED=True)
class FED101MemberTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username="fed-learner", password="pass123!!")
        self.other = User.objects.create_user(username="fed-other", password="pass123!!")
        self.assessor = User.objects.create_user(username="fed-assessor", password="pass123!!")
        for user in [self.user, self.other]:
            User_Registration_Table.objects.create(user=user, full_name=user.username,
                active_status="approved", study_path="FRT_DEV", github_url="https://github.com/example")
        self.unit = fed101.catalogue()["units"][0]
        self.version, self.bank = fed101.practice_catalogue()
        self.url = fed101.lab_route(self.unit)

    def test_guest_and_unapproved_denied(self):
        self.assertEqual(self.client.get(self.url, HTTP_HOST=HOST).status_code, 302)
        self.client.force_login(self.assessor)
        self.assertEqual(self.client.get(self.url, HTTP_HOST=HOST).status_code, 403)

    def practice(self):
        questions = fed101.question_rows(self.user, self.version, self.bank[self.unit["code"]])
        payload = {"action":"practice","revision":self.version}
        for i,q in enumerate(questions):
            payload[q["name"]] = str(q["order"].index(self.bank[self.unit["code"]][i]["answer"]))
        return self.client.post(self.url, payload, HTTP_HOST=HOST)

    def test_server_grading_immutable_submission_and_isolation(self):
        self.client.force_login(self.user)
        evidence = {"action":"submit","revision":self.version,"html":"<h1>Demo</h1>","css":"","js":"","reflection":"Independent demo and tests."}
        self.assertEqual(self.client.post(self.url, evidence, HTTP_HOST=HOST).status_code,403)
        self.assertEqual(self.practice().status_code,302)
        attempt = FoundationPracticeAttempt.objects.get(user=self.user, version=self.version)
        self.assertEqual((attempt.correct, attempt.total),(4,4))
        self.assertEqual(self.client.post(self.url,{**evidence,"evidence":"http://evil.example"},HTTP_HOST=HOST).status_code,400)
        self.assertEqual(self.client.post(self.url, evidence, HTTP_HOST=HOST).status_code,302)
        record = LessonSubmission.objects.get(user=self.user,revision=self.version)
        self.assertEqual(record.status,"submitted")
        self.assertEqual(self.client.post(self.url,{**evidence,"html":"changed"},HTTP_HOST=HOST).status_code,400)
        record.refresh_from_db()
        self.assertIn("Demo",record.answer)
        self.assertNotIn("changed",record.answer)
        grade = SubmissionGrade.objects.create(submission=record,grader=self.assessor,practical=45,defence=22,documentation=8,feedback="Independent review")
        self.assertTrue(fed101.graded_pass(grade))
        self.assertContains(self.client.get(self.url,HTTP_HOST=HOST),"Reviewed — passed")
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get(self.url,HTTP_HOST=HOST),"Independent review")
        self.assertNotContains(self.client.get(self.url,HTTP_HOST=HOST),"Reviewed — passed")
        self.assertEqual(fed101.snapshot(self.other)[0]["record"], None)

    def test_malformed_and_capstone_locked(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(self.url,{"action":"practice","revision":self.version,"q0":"1"},HTTP_HOST=HOST).status_code,400)
        capstone = fed101.catalogue()["units"][-1]
        url = fed101.lab_route(capstone)
        self.assertContains(self.client.get(url,HTTP_HOST=HOST),"Capstone locked")
        self.assertEqual(self.client.post(url,{"action":"practice","revision":self.version},HTTP_HOST=HOST).status_code,403)
        self.assertFalse(FoundationPracticeAttempt.objects.exists())

    def test_failed_lab_reassessment_preserves_history(self):
        self.client.force_login(self.user)
        self.practice()
        payload={"action":"submit","revision":self.version,"html":"<h1>First</h1>","reflection":"First attempt"}
        self.assertEqual(self.client.post(self.url,payload,HTTP_HOST=HOST).status_code,302)
        old=LessonSubmission.objects.get(user=self.user,revision=self.version)
        SubmissionGrade.objects.create(submission=old,grader=self.assessor,practical=20,defence=10,documentation=5,feedback="Improve.")
        self.assertEqual(self.client.post(self.url,{**payload,"html":"<h1>Second</h1>"},HTTP_HOST=HOST).status_code,302)
        self.assertEqual(LessonSubmission.objects.filter(user=self.user,revision=self.version).count(),2)
        self.assertEqual(old.grades.count(),1)
        self.assertIn("First",old.answer)
        state=fed101.snapshot(self.user)[0]
        self.assertIn("Second",state["record"].answer)
        self.assertFalse(state["passed"])

    def test_capstone_unlock_and_completion(self):
        for row in fed101.catalogue()["units"][:-1]:
            FoundationPracticeAttempt.objects.create(user=self.user,version=self.version,unit=row["code"],correct=3,total=4)
            record=LessonSubmission.objects.create(user=self.user,lesson_key=fed101.lesson_key(row),revision=self.version,
                activity_key=fed101.LAB_KEY,activity_title=row["title"],lesson_title=fed101.TITLE,status="submitted",submitted_at=timezone.now())
            SubmissionGrade.objects.create(submission=record,grader=self.assessor,practical=45,defence=20,documentation=8,feedback="Reviewed.")
        self.client.force_login(self.user)
        self.assertNotContains(self.client.get(fed101.lab_route(fed101.catalogue()["units"][-1]),HTTP_HOST=HOST),"Capstone locked")
        self.assertFalse(fed101.all_passed(fed101.snapshot(self.user)))
