"""Whole-course route correspondence; no modification of immutable assessment contracts."""
import re
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.html import escape
from .foundation_v3 import units, curriculum, json_equal
from .foundation_expanded import UNIT_LESSONS, assessed_notes, PREPARATORY_KEYS, PROJECT_TOPICS
from .foundation_teaching import for_unit, guided_for_unit
from .df_professional import KEYS, sections
from .df_laboratories import catalogue as lab_catalogue
from .models import FoundationUnitProgress, FoundationPracticeAttempt, LessonSubmission


@override_settings(BIH_PUBLIC_LEARNING_ENABLED=True, BIH_PUBLIC_LEARNING_PREVIEW=True, ENVIRONMENT="test")
class CourseCorrespondenceAuditTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_superuser(username="correspondence-audit")
        self.client.force_login(self.admin)

    def test_all_assessed_lesson_stages_use_the_same_unit_and_contract(self):
        for unit in units():
            key = unit["key"]
            stages = ("learn", "demo", "practice", "lab", "results") if unit["kind"] == "lab" else ("lab", "results")
            for stage in stages:
                with self.subTest(unit=key, stage=stage):
                    response = self.client.get(reverse("learning:foundation_v3", args=[key]), {"stage": stage})
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.context["unit"]["key"], key)
                    self.assertEqual(response.context["unit"]["title"], unit["title"])
                    self.assertEqual(response.context["stage"], stage)
                    self.assertNotContains(response, "V4 expanded learning notes")
                    self.assertNotContains(response, "V4 supplementary practice")
                    self.assertContains(response, "Course contents")
                    if stage == "learn":
                        notes = response.context["expanded_notes"]
                        expected = assessed_notes(key)
                        if key == "lab-06":
                            depth = response.context["dictionary_depth"]
                            self.assertEqual(depth["id"], "depth-lab-06")
                            self.assertContains(response, 'data-v4-lesson="depth-lab-06"', count=1)
                            expected = [n for n in expected if n["id"] != depth["id"]]
                        self.assertEqual([n["id"] for n in notes], [n["id"] for n in expected])
                        self.assertTrue(notes, key)
                        self.assertFalse(any(n["id"] in (*PREPARATORY_KEYS, *PROJECT_TOPICS) for n in notes))
                    if stage == "demo":
                        self.assertEqual(response.context["teaching"], for_unit(unit))
                        self.assertEqual(response.context["guided"], guided_for_unit(unit))
                    if stage == "practice":
                        self.assertEqual({q["id"]: q["prompt"] for q in response.context["questions"]},
                                         {q["id"]: q["prompt"] for q in unit["questions"]})
                    if stage == "lab" and unit["kind"] == "lab":
                        expected = unit
                        if key == "lab-01":
                            from .lab01_challenge import active_unit as lab_active_unit
                            expected = lab_active_unit(unit, response.context["record"])
                        self.assertEqual(response.context["cases"], expected["tests"])
                        self.assertEqual(response.context["unit"]["starter"], expected["starter"])
                        self.assertEqual(response.context["unit"]["task"], expected["task"])
        self.assertEqual(FoundationUnitProgress.objects.count(), 0)
        self.assertEqual(FoundationPracticeAttempt.objects.count(), 0)
        self.assertEqual(LessonSubmission.objects.count(), 0)

    def test_output_questions_and_function_cases_share_contract(self):
        for lab in curriculum()["labs"]:
            with self.subTest(lab=lab["id"]):
                function = re.search(r"def (\w+)\(", lab["starter"]).group(1)
                self.assertTrue(all(t["function"] == function for t in lab["tests"]))
                outputs = [q for q in lab["questions"] if q["kind"] == "output"]
                self.assertEqual(len(outputs), len(lab["tests"]))
                for q, case in zip(outputs, lab["tests"]):
                    self.assertIn("result of " + function + "(", q["prompt"])
                    self.assertIn(lab["task"], q["prompt"])
                    self.assertTrue(json_equal(q["answer"], case["expected"]))

    def test_professional_competencies_notes_and_all_laboratory_routes_correspond(self):
        _, labs = lab_catalogue()
        for key in KEYS:
            response = self.client.get(reverse("learning:df_professional", args=[key]))
            self.assertEqual(response.context["key"], key)
            self.assertContains(response, reverse("learning:df_laboratories", args=[key]))
            for filename in ("df_original.md", "df_visual_extension.md"):
                self.assertTrue(sections(filename)[key].startswith("# " + key.upper() + " — "))
            index = self.client.get(reverse("learning:df_laboratories", args=[key]))
            matching = [lab for lab in labs if lab["competency"] == key]
            self.assertEqual([r["id"] for r in index.context["labs"]], [r["id"] for r in matching])
            for lab in matching:
                result = self.client.get(reverse("learning:df_laboratory", args=[key, lab["id"]]))
                self.assertEqual(result.context["lab"], lab)
                self.assertEqual(result.context["cases"], lab["tests"])
                self.assertContains(result, lab["title"])
                self.assertContains(result, escape(lab["task"]))
