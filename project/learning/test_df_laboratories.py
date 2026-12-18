"""Reference and protected-workspace regression tests for the new formative labs."""
import importlib.util
import json
from pathlib import Path
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from users.models import User_Registration_Table
from v4learning.models import PracticePack, LabDraft
from .df_laboratories import catalogue, SOURCE
from .models import FoundationUnitProgress, FoundationPracticeAttempt, LessonSubmission
from .foundation_v3 import snapshot


class ProfessionalLaboratoryTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_superuser(username="formative-lab-admin")
        self.client.force_login(self.admin)
        self.revision, self.labs = catalogue()

    def test_reference_cases(self):
        references = json.loads((Path(__file__).with_name("professional_content") /
                                 "formative_reference.json").read_text())
        self.assertEqual(set(references), {lab["id"] for lab in self.labs})
        self.assertEqual(len(self.labs), 42)
        self.assertEqual(sum(lab["competency"] == "df005" for lab in self.labs), 15)
        for lab in self.labs:
            with self.subTest(laboratory=lab["id"]):
                namespace = {}
                compile(lab["starter"], lab["id"], "exec")
                exec(compile(references[lab["id"]], lab["id"], "exec"), namespace)
                for case in lab["tests"]:
                    if "import pandas" in references[lab["id"]] and importlib.util.find_spec("pandas") is None:
                        continue  # scientific-dependency CI job covers these cases
                    actual = namespace[case["function"]](*case["args"])
                    self.assertEqual(actual, case["expected"])

    def test_all_labs_render_with_tests_and_no_solution(self):
        for lab in self.labs:
            url = reverse("learning:df_laboratory", args=[lab["competency"], lab["id"]])
            response = self.client.get(url)
            self.assertContains(response, lab["id"].upper())
            self.assertContains(response, "data-python-test")
            self.assertContains(response, "data-python-plot")
            self.assertContains(response, "NotImplementedError")
        self.assertFalse(PracticePack.objects.filter(source=SOURCE).exists())

    def test_formative_drafts_are_isolated_from_assessment_and_existing_pack(self):
        previous = PracticePack.objects.create(revision="original-practice", source="Existing",
                                               approved=True, content={"laboratories": []})
        old = LabDraft.objects.create(pack=previous, user=self.admin, laboratory="old", code="old code", completed=True)
        before = [(row["key"], row["unlocked"], row["complete"]) for row in snapshot(self.admin)]
        counts = [m.objects.count() for m in (FoundationUnitProgress, FoundationPracticeAttempt, LessonSubmission)]
        url = reverse("learning:df_laboratory", args=["df005", "df005-l01"])
        payload = {"revision": self.revision, "code": "print(70)", "reflection": "Known sigma assumption."}
        self.assertEqual(self.client.post(url, {**payload, "action": "save"}).status_code, 302)
        self.assertContains(self.client.get(url), "Draft saved")
        self.assertEqual(self.client.post(url, {**payload, "action": "complete"}).status_code, 302)
        self.assertContains(self.client.get(url), "Self-completed")
        old.refresh_from_db()
        self.assertEqual(old.code, "old code")
        self.assertTrue(old.completed)
        self.assertEqual(before, [(row["key"], row["unlocked"], row["complete"]) for row in snapshot(self.admin)])
        self.assertEqual(counts, [m.objects.count() for m in (FoundationUnitProgress, FoundationPracticeAttempt, LessonSubmission)])
        other = get_user_model().objects.create_superuser(username="other-formative-user")
        self.client.force_login(other)
        self.assertNotContains(self.client.get(url), "Known sigma assumption.")

    def test_bad_requests_and_path_scope(self):
        url = reverse("learning:df_laboratory", args=["df005", "df005-l01"])
        self.assertEqual(self.client.post(url, {"action":"complete", "revision":self.revision}).status_code, 400)
        self.assertEqual(self.client.post(url, {"action":"save", "revision":"old"}).status_code, 400)
        self.assertEqual(self.client.get(reverse("learning:df_laboratory", args=["df004", "df005-l01"])).status_code, 404)
        self.client.logout()
        self.assertNotEqual(self.client.get(url).status_code, 200)
        user = get_user_model().objects.create_user(username="nondata-lab")
        User_Registration_Table.objects.create(user=user, active_status="approved", study_path="FRT_DEV")
        self.client.force_login(user)
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_all_competency_pages_link_to_labs(self):
        from .df_professional import KEYS
        for key in KEYS:
            self.assertContains(self.client.get(reverse("learning:df_professional", args=[key])),
                                reverse("learning:df_laboratories", args=[key]))
