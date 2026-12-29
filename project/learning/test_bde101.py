import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest import skipUnless

from django.db import connection, transaction, IntegrityError

from django.test import SimpleTestCase, TestCase, override_settings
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
        self.assertEqual(len(published_rows()), 65)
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

    def test_module_02_visual_and_content_contract(self):
        release = teaching("02")
        rows = release["lessons"]
        self.assertEqual(release["release"], "1.3")
        self.assertEqual(len(rows), 8)
        self.assertEqual(sum(r["minutes"] for r in rows), 1560)
        self.assertEqual(sum(len(r["questions"]) for r in rows), 32)
        self.assertEqual(sum(len(r["simulation"]["scenarios"]) for r in rows), 24)
        self.assertEqual(sum(len(r["visuals"]) for r in rows), 24)
        self.assertEqual(sum("visual_model" in r for r in rows), 5)
        self.assertEqual(sum("sql_check" in r["example"] for r in rows), 7)
        for row in rows:
            with self.subTest(lesson=row["id"]):
                self.assertGreaterEqual(len(row["sections"]), 4)
                self.assertEqual(len(row["competency"]), 4)
                self.assertTrue(row["practice"]["challenge"])
                for visual in row["visuals"]:
                    if visual["kind"] == "table":
                        self.assertTrue(all(len(cells) == len(visual["headers"]) for cells in visual["rows"]))
                    elif visual["kind"] == "erd":
                        self.assertEqual(len(visual["nodes"]), 3)
                        self.assertEqual(len(visual["relations"]), 2)
                    elif visual["kind"] == "bars":
                        self.assertEqual([bar["value"] for bar in visual["bars"]], [2, 1, 0])
                        self.assertTrue(all(0 <= bar["width"] <= 100 for bar in visual["bars"]))
                    else:
                        self.assertEqual(visual["kind"], "flow")
                        self.assertGreaterEqual(len(visual["nodes"]), 3)
                response = self.client.get(reverse("public_learning:bde101_lesson", args=[row["slug"]]), HTTP_HOST=HOST)
                self.assertContains(response, "data-bde-visual>", count=3)
                self.assertContains(response, "Expected output")
                if "visual_model" in row:
                    self.assertContains(response, "data-bde-model-case>", count=len(row["visual_model"]["cases"]))
                    for case in row["visual_model"]["cases"]:
                        self.assertTrue(all(len(cells) == len(case["headers"]) for cells in case["rows"]))
        self.assertContains(response, "#bde-project-02")

    def test_module_03_visual_and_content_contract(self):
        release = teaching("03")
        rows = release["lessons"]
        self.assertEqual(release["release"], "1.4")
        self.assertEqual(len(rows), 8)
        self.assertEqual(sum(r["minutes"] for r in rows), 1680)
        self.assertEqual(sum(len(r["questions"]) for r in rows), 32)
        self.assertEqual(sum(len(r["simulation"]["scenarios"]) for r in rows), 24)
        self.assertEqual(sum(len(r["visuals"]) for r in rows), 24)
        self.assertEqual(sum("visual_model" in r for r in rows), 6)
        for row in rows:
            with self.subTest(lesson=row["id"]):
                self.assertGreaterEqual(len(row["sections"]), 4)
                self.assertEqual(len(row["competency"]), 4)
                self.assertTrue(row["practice"]["challenge"])
                self.assertTrue(row["example"]["expected_output"])
                for visual in row["visuals"]:
                    if visual["kind"] == "table":
                        self.assertTrue(all(len(c) == len(visual["headers"]) for c in visual["rows"]))
                    else:
                        self.assertEqual(visual["kind"], "flow")
                        self.assertGreaterEqual(len(visual["nodes"]), 3)
                response = self.client.get(reverse("public_learning:bde101_lesson", args=[row["slug"]]), HTTP_HOST=HOST)
                self.assertContains(response, "data-bde-visual>", count=3)
                self.assertContains(response, "Open the runnable Django practice project")
                self.assertContains(response, "Expected output")
                if "visual_model" in row:
                    self.assertContains(response, "data-bde-model-case>", count=len(row["visual_model"]["cases"]))
                    for case in row["visual_model"]["cases"]:
                        self.assertTrue(all(len(c) == len(case["headers"]) for c in case["rows"]))
        self.assertContains(response, "#bde-project-03")

    def test_module_04_visual_and_content_contract(self):
        release = teaching("04")
        rows = release["lessons"]
        self.assertEqual(release["release"], "1.5")
        self.assertEqual(len(rows), 8)
        self.assertEqual(sum(r["minutes"] for r in rows), 1800)
        self.assertEqual(sum(len(r["questions"]) for r in rows), 32)
        self.assertEqual(sum(len(r["simulation"]["scenarios"]) for r in rows), 24)
        self.assertEqual(sum(len(r["visuals"]) for r in rows), 24)
        self.assertEqual(sum("visual_model" in r for r in rows), 6)
        for row in rows:
            with self.subTest(lesson=row["id"]):
                self.assertGreaterEqual(len(row["sections"]), 4)
                self.assertEqual(len(row["competency"]), 4)
                self.assertTrue(row["practice"]["challenge"])
                self.assertTrue(row["example"]["expected_output"])
                for visual in row["visuals"]:
                    if visual["kind"] == "table":
                        self.assertTrue(all(len(c) == len(visual["headers"]) for c in visual["rows"]))
                    else:
                        self.assertEqual(visual["kind"], "flow")
                        self.assertGreaterEqual(len(visual["nodes"]), 3)
                response = self.client.get(reverse("public_learning:bde101_lesson", args=[row["slug"]]), HTTP_HOST=HOST)
                self.assertContains(response, "data-bde-visual>", count=3)
                self.assertContains(response, "Open the runnable REST API practice project")
                self.assertContains(response, "Expected output")
                if "visual_model" in row:
                    self.assertContains(response, "data-bde-model-case>", count=len(row["visual_model"]["cases"]))
                    for case in row["visual_model"]["cases"]:
                        self.assertTrue(all(len(c) == len(case["headers"]) for c in case["rows"]))
        self.assertContains(response, "#bde-project-04")

    def test_module_05_visual_and_content_contract(self):
        release = teaching("05")
        rows = release["lessons"]
        self.assertEqual(release["release"], "1.6")
        self.assertEqual(len(rows), 7)
        self.assertEqual(sum(r["minutes"] for r in rows), 1440)
        self.assertEqual(sum(len(r["questions"]) for r in rows), 28)
        self.assertEqual(sum(len(r["simulation"]["scenarios"]) for r in rows), 21)
        self.assertEqual(sum(len(r["visuals"]) for r in rows), 21)
        self.assertEqual(sum("visual_model" in r for r in rows), 7)
        for row in rows:
            with self.subTest(lesson=row["id"]):
                self.assertGreaterEqual(len(row["sections"]), 4)
                self.assertEqual(len(row["competency"]), 4)
                self.assertTrue(row["practice"]["challenge"])
                self.assertTrue(row["example"]["expected_output"])
                for visual in row["visuals"]:
                    if visual["kind"] == "table":
                        self.assertTrue(all(len(c) == len(visual["headers"]) for c in visual["rows"]))
                    else:
                        self.assertEqual(visual["kind"], "flow")
                        self.assertGreaterEqual(len(visual["nodes"]), 3)
                response = self.client.get(reverse("public_learning:bde101_lesson", args=[row["slug"]]), HTTP_HOST=HOST)
                self.assertContains(response, "data-bde-visual>", count=3)
                self.assertContains(response, "Open the runnable security practice project")
                self.assertContains(response, "Expected output")
                if "visual_model" in row:
                    self.assertContains(response, "data-bde-model-case>", count=len(row["visual_model"]["cases"]))
                    for case in row["visual_model"]["cases"]:
                        self.assertTrue(all(len(c) == len(case["headers"]) for c in case["rows"]))
        self.assertContains(response, "#bde-project-05")

    def test_module_06_visual_and_content_contract(self):
        release = teaching("06")
        rows = release["lessons"]
        self.assertEqual(release["release"], "1.7")
        self.assertEqual(len(rows), 6)
        self.assertEqual(sum(r["minutes"] for r in rows), 1200)
        self.assertEqual(sum(len(r["questions"]) for r in rows), 24)
        self.assertEqual(sum(len(r["simulation"]["scenarios"]) for r in rows), 18)
        self.assertEqual(sum(len(r["visuals"]) for r in rows), 18)
        self.assertEqual(sum("visual_model" in r for r in rows), 6)
        for row in rows:
            with self.subTest(lesson=row["id"]):
                self.assertGreaterEqual(len(row["sections"]), 4)
                self.assertEqual(len(row["competency"]), 4)
                self.assertTrue(row["practice"]["challenge"])
                self.assertTrue(row["example"]["expected_output"])
                for visual in row["visuals"]:
                    if visual["kind"] == "table":
                        self.assertTrue(all(len(c) == len(visual["headers"]) for c in visual["rows"]))
                    else:
                        self.assertEqual(visual["kind"], "flow")
                        self.assertGreaterEqual(len(visual["nodes"]), 3)
                response = self.client.get(reverse("public_learning:bde101_lesson", args=[row["slug"]]), HTTP_HOST=HOST)
                self.assertContains(response, "data-bde-visual>", count=3)
                self.assertContains(response, "Open the runnable QA practice project")
                self.assertContains(response, "Expected output")
                if "visual_model" in row:
                    self.assertContains(response, "data-bde-model-case>", count=len(row["visual_model"]["cases"]))
                    for case in row["visual_model"]["cases"]:
                        self.assertTrue(all(len(c) == len(case["headers"]) for c in case["rows"]))
        self.assertContains(response, "#bde-project-06")

    def test_module_07_visual_and_content_contract(self):
        release = teaching("07")
        rows = release["lessons"]
        self.assertEqual(release["release"], "1.8")
        self.assertEqual(len(rows), 6)
        self.assertEqual(sum(r["minutes"] for r in rows), 1080)
        self.assertEqual(sum(len(r["questions"]) for r in rows), 24)
        self.assertEqual(sum(len(r["simulation"]["scenarios"]) for r in rows), 18)
        self.assertEqual(sum(len(r["visuals"]) for r in rows), 18)
        self.assertEqual(sum("visual_model" in r for r in rows), 6)
        for row in rows:
            with self.subTest(lesson=row["id"]):
                self.assertGreaterEqual(len(row["sections"]), 4)
                self.assertEqual(len(row["competency"]), 4)
                self.assertTrue(row["practice"]["challenge"])
                self.assertTrue(row["example"]["expected_output"])
                for visual in row["visuals"]:
                    if visual["kind"] == "table":
                        self.assertTrue(all(len(c) == len(visual["headers"]) for c in visual["rows"]))
                    else:
                        self.assertEqual(visual["kind"], "flow")
                        self.assertGreaterEqual(len(visual["nodes"]), 3)
                response = self.client.get(reverse("public_learning:bde101_lesson", args=[row["slug"]]), HTTP_HOST=HOST)
                self.assertContains(response, "data-bde-visual>", count=3)
                self.assertContains(response, "Open the runnable performance practice project")
                self.assertContains(response, "Expected output")
                if "visual_model" in row:
                    self.assertContains(response, "data-bde-model-case>", count=len(row["visual_model"]["cases"]))
                    for case in row["visual_model"]["cases"]:
                        self.assertTrue(all(len(c) == len(case["headers"]) for c in case["rows"]))
        self.assertContains(response, "#bde-project-07")

    def test_module_08_visual_and_content_contract(self):
        release = teaching("08")
        rows = release["lessons"]
        self.assertEqual(release["release"], "1.9")
        self.assertEqual(len(rows), 6)
        self.assertEqual(sum(r["minutes"] for r in rows), 1080)
        self.assertEqual(sum(len(r["questions"]) for r in rows), 24)
        self.assertEqual(sum(len(r["simulation"]["scenarios"]) for r in rows), 18)
        self.assertEqual(sum(len(r["visuals"]) for r in rows), 18)
        self.assertEqual(sum("visual_model" in r for r in rows), 6)
        for row in rows:
            with self.subTest(lesson=row["id"]):
                self.assertGreaterEqual(len(row["sections"]), 4)
                self.assertEqual(len(row["competency"]), 4)
                self.assertTrue(row["practice"]["challenge"])
                self.assertTrue(row["example"]["expected_output"])
                for visual in row["visuals"]:
                    if visual["kind"] == "table":
                        self.assertTrue(all(len(c) == len(visual["headers"]) for c in visual["rows"]))
                    else:
                        self.assertEqual(visual["kind"], "flow")
                        self.assertGreaterEqual(len(visual["nodes"]), 3)
                response = self.client.get(reverse("public_learning:bde101_lesson", args=[row["slug"]]), HTTP_HOST=HOST)
                self.assertContains(response, "data-bde-visual>", count=3)
                self.assertContains(response, "Open the runnable deployment practice project")
                self.assertContains(response, "Expected output")
                if "visual_model" in row:
                    self.assertContains(response, "data-bde-model-case>", count=len(row["visual_model"]["cases"]))
                    for case in row["visual_model"]["cases"]:
                        self.assertTrue(all(len(c) == len(case["headers"]) for c in case["rows"]))
        self.assertContains(response, "#bde-project-08")

    def test_django_companion_in_clean_local_environment(self):
        """Run the tracked tutorial project in a temp copy, not the BIH database."""
        fixture = Path(__file__).with_name("bde101_examples") / "module03"
        commands = [
            ["check"], ["makemigrations", "--check", "--dry-run"],
            ["migrate", "--noinput"], ["seed_demo"], ["seed_demo"],
            ["test", "catalog", "--noinput", "--verbosity", "1"],
        ]
        with tempfile.TemporaryDirectory() as directory:
            cwd = Path(directory) / "practice"
            shutil.copytree(fixture, cwd)
            env = os.environ.copy()
            for key in ("DJANGO_SETTINGS_MODULE", "PYTHONPATH", "DJANGO_CONFIGURATION"):
                env.pop(key, None)
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            for command in commands:
                with self.subTest(command=command):
                    result = subprocess.run([sys.executable, "manage.py", *command],
                                            cwd=cwd, env=env, capture_output=True, text=True, timeout=120)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_overview_and_access_boundary(self):
        url = reverse("public_learning:bde101_home")
        response = self.client.get(url, HTTP_HOST=HOST)
        self.assertContains(response, "BDE101 — Backend Development Foundations")
        self.assertContains(response, "data-module-id=", count=10)
        self.assertContains(response, "data-lesson-id=", count=69)
        self.assertContains(response, "Study material available", count=65)
        self.assertContains(response, "Modules 00–08 available.")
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


@skipUnless(connection.vendor == "postgresql", "SQL examples require PostgreSQL")
class BDE101Module02PostgreSQLTests(TestCase):
    """Run only version-controlled teaching SQL on temporary tables in the CI database."""

    def test_sql_examples_and_integrity_failures(self):
        for row in teaching("02")["lessons"]:
            check = row["example"].get("sql_check")
            if not check:
                continue  # local installation and role setup is environment-dependent
            with self.subTest(lesson=row["id"]), transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute(check["setup"])
                    cursor.execute(check["query"])
                    self.assertEqual([list(record) for record in cursor.fetchall()], check["expected"])
                    for extra in check.get("additional", []):
                        cursor.execute(extra["query"])
                        self.assertEqual([list(record) for record in cursor.fetchall()], extra["expected"])
                    for rejected in check.get("rejections", []):
                        with self.assertRaises(IntegrityError), transaction.atomic():
                            cursor.execute(rejected)
                    cursor.execute(check["query"])
                    self.assertEqual([list(record) for record in cursor.fetchall()], check["expected"])
                # Undo all example objects and data; nothing reaches app or learner tables.
                transaction.set_rollback(True)
