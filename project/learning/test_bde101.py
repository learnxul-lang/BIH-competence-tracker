import subprocess
import sys
import tempfile

from django.test import SimpleTestCase, override_settings
from django.urls import reverse

from .bde101 import curriculum, published_rows, teaching


HOST = "learn.beaconinnovationhub.co.za"


@override_settings(ALLOWED_HOSTS=[HOST, "testserver"], BIH_PUBLIC_LEARNING_ENABLED=True)
class BDE101CurriculumTests(SimpleTestCase):
    def test_curriculum_integrity(self):
        data = curriculum()
        self.assertEqual(data["version"], "1.0")
        self.assertEqual(len(data["modules"]), 10)
        self.assertEqual(sum(m["hours"] for m in data["modules"]), 232)
        ids = [lesson["id"] for m in data["modules"] for lesson in m["lessons"]]
        self.assertEqual(len(ids), 69)
        self.assertEqual(len(set(ids)), 69)
        self.assertEqual(sum(a["weight"] for a in data["assessment"]), 100)
        for index, module in enumerate(data["modules"]):
            self.assertEqual(module["id"], f"{index:02d}")
            self.assertTrue(module["competency"])
            self.assertTrue(module["project"])
            for offset, lesson in enumerate(module["lessons"], 1):
                self.assertEqual(lesson["id"], f"{index:02d}.{offset:02d}")

    def test_module_00_content_contract(self):
        release = teaching()
        rows = release["lessons"]
        self.assertEqual(release["release"], "1.1")
        self.assertEqual(len(rows), 6)
        self.assertEqual(sum(r["minutes"] for r in rows), 720)
        self.assertEqual(sum(len(r["questions"]) for r in rows), 24)
        self.assertEqual(sum(len(r["simulation"]["scenarios"]) for r in rows), 18)
        for row in rows:
            self.assertGreaterEqual(len(row["sections"]), 5)
            self.assertTrue(row["practice"]["challenge"])
            self.assertTrue(row["example"]["code"])
            self.assertEqual(len(row["competency"]), 4)

    def test_module_01_content_and_executable_examples(self):
        release = teaching("01")
        rows = release["lessons"]
        self.assertEqual(release["release"], "1.2")
        self.assertEqual(len(rows), 10)
        self.assertEqual(sum(row["minutes"] for row in rows), 2160)
        self.assertEqual(sum(len(row["questions"]) for row in rows), 40)
        self.assertEqual(sum(len(row["simulation"]["scenarios"]) for row in rows), 30)
        self.assertEqual(len(published_rows()), 16)
        for row in rows:
            with self.subTest(lesson=row["id"]), tempfile.TemporaryDirectory() as cwd:
                self.assertGreaterEqual(len(row["sections"]), 4)
                self.assertEqual(len(row["competency"]), 4)
                self.assertTrue(row["practice"]["challenge"])
                self.assertEqual(row["example"]["format"], "Python")
                # Only trusted, version-controlled teaching examples execute in CI.
                result = subprocess.run([sys.executable, "-I", "-c", row["example"]["code"]],
                                        cwd=cwd, capture_output=True, text=True, timeout=5, check=True)
                self.assertEqual(result.stdout.rstrip(), row["example"]["expected_output"])
        response = self.client.get(reverse("public_learning:bde101_lesson", args=[rows[-1]["slug"]]), HTTP_HOST=HOST)
        self.assertContains(response, "#bde-project-01")
        self.assertContains(response, "Expected output")

    def test_overview_and_access_boundary(self):
        url = reverse("public_learning:bde101_home")
        response = self.client.get(url, HTTP_HOST=HOST)
        self.assertContains(response, "BDE101 — Backend Development Foundations")
        self.assertContains(response, "data-module-id=", count=10)
        self.assertContains(response, "data-lesson-id=", count=69)
        self.assertContains(response, "Study material available", count=16)
        self.assertContains(response, "Modules 00–01 available.")
        self.assertContains(response, "Later modules, formal laboratories, graded assessments and enrolment remain in development.")
        for row in published_rows():
            self.assertContains(response, reverse("public_learning:bde101_lesson", args=[row["slug"]]))
        self.assertEqual(response["X-Robots-Tag"], "noindex, follow")
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url, HTTP_HOST=HOST).status_code, 405)

    def test_public_lessons_and_unreleased_route(self):
        for index, row in enumerate(published_rows()):
            with self.subTest(lesson=row["id"]):
                url = reverse("public_learning:bde101_lesson", args=[row["slug"]])
                response = self.client.get(url, HTTP_HOST=HOST)
                self.assertContains(response, row["title"])
                self.assertContains(response, "data-bde-scenario=", count=3)
                self.assertContains(response, "data-bde-question", count=4)
                self.assertContains(response, "Competency checklist")
                self.assertContains(response, "ungraded practice questions")
                self.assertContains(response, "Guided self-study")
                self.assertEqual(response["X-Robots-Tag"], "noindex, follow")
                self.assertEqual(self.client.get(url).status_code, 404)
                self.assertEqual(self.client.post(url, HTTP_HOST=HOST).status_code, 405)
                if index == 2:
                    self.assertContains(response, "&lt;h1&gt;BDE101 local request&lt;/h1&gt;")
        self.assertEqual(self.client.get(reverse("public_learning:bde101_lesson", args=["unreleased"]), HTTP_HOST=HOST).status_code, 404)

    @override_settings(BIH_PUBLIC_LEARNING_ENABLED=False)
    def test_disabled(self):
        self.assertEqual(self.client.get(reverse("public_learning:bde101_home"), HTTP_HOST=HOST).status_code, 404)
        self.assertEqual(self.client.get(reverse("public_learning:bde101_lesson", args=[teaching()["lessons"][0]["slug"]]), HTTP_HOST=HOST).status_code, 404)
