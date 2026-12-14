from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from learning.foundation_v3 import units, VERSION
from learning.foundation_expanded import UNIT_LESSONS, expanded_notes
from learning.public_learning import catalogue
from learning.models import FoundationUnitProgress, FoundationPracticeAttempt, LessonSubmission, SubmissionGrade
from users.models import User_Registration_Table

@override_settings(BIH_PUBLIC_LEARNING_ENABLED=True, BIH_PUBLIC_LEARNING_PREVIEW=True, ENVIRONMENT="test")
class ExpandedFoundationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="expanded-learner")
        User_Registration_Table.objects.create(user=self.user, active_status="approved", study_path="DS")
        self.client.force_login(self.user)
        self.url = reverse("learning:foundation_v3", args=["lab-01"])

    def test_all_official_labs_and_all_43_lessons_mapped(self):
        self.assertEqual(set(UNIT_LESSONS), {u["key"] for u in units() if u["kind"] == "lab"})
        self.assertEqual({i for ids in UNIT_LESSONS.values() for i in ids}, {r["id"] for r in catalogue()["lessons"]})
        for key in UNIT_LESSONS:
            self.assertEqual([n["id"] for n in expanded_notes(key) if n["id"] in UNIT_LESSONS[key]], UNIT_LESSONS[key])

    def test_source_manifest_fidelity_and_access(self):
        from learning.v22_source import source_manifest, source_section, decode_private
        manifest = source_manifest()
        self.assertEqual(set(manifest["lesson_ids"]), {r["id"] for r in catalogue()["lessons"]})
        self.assertEqual(manifest["counts"]["demos"], 60)
        self.assertEqual(manifest["counts"]["worked_examples"], 138)
        self.assertEqual(manifest["counts"]["practice_items"], 231)
        public = "".join(source_section(k) for k in manifest["parts"])
        self.assertEqual(public.count("data-v22-demo="), 54)
        self.assertNotIn("Practise independently:", public)
        self.assertNotIn("Reveal explanation", public)
        self.assertFalse(source_section("source-lab-01"))
        self.assertIsNone(decode_private("not-a-pack"))
        runtime = reverse("learning:v22_source_runtime", args=["lab-13"])
        self.assertEqual(self.client.get(runtime).status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get(runtime).status_code, 302)

    def test_learn_replaced_in_place_no_progress_changes(self):
        response = self.client.get(self.url, {"stage": "learn"})
        self.assertContains(response, 'data-v4-lesson="v4-01-variables-and-types"')
        self.assertContains(response, "Variables, type choices and conversion in detail")
        self.assertContains(response, 'data-v4-demo="stock"')
        self.assertContains(response, "public_learning/v22_source.js")
        self.assertNotContains(response, "What you will learn")
        self.assertContains(response, 'value="learn"')
        self.assertEqual(FoundationUnitProgress.objects.count(), 0)
        self.assertEqual(FoundationPracticeAttempt.objects.count(), 0)
        self.assertEqual(LessonSubmission.objects.count(), 0)
        self.assertEqual(SubmissionGrade.objects.count(), 0)
        self.assertEqual(self.client.post(self.url, {"version": VERSION, "action": "learn"}).status_code, 302)
        self.assertTrue(FoundationUnitProgress.objects.get(user=self.user, unit="lab-01").learned)
        self.assertNotContains(self.client.get(self.url, {"stage": "demo"}), 'data-v4-lesson=')
        self.assertEqual(self.client.get(reverse("learning:foundation_v3", args=["lab-02"])).status_code, 403)

    @override_settings(BIH_PUBLIC_LEARNING_PREVIEW=False, ENVIRONMENT="production", BIH_PUBLIC_LEARNING_APPROVED_REVISION="", BIH_PUBLIC_LEARNING_APPROVED_LESSONS="")
    def test_unapproved_content_not_embedded(self):
        self.assertEqual(expanded_notes("lab-01"), [])

    @override_settings(BIH_PUBLIC_LEARNING_ENABLED=False)
    def test_flag_off_preserves_legacy_fallback(self):
        response = self.client.get(self.url, {"stage": "learn"})
        self.assertContains(response, "What you will learn")
        self.assertNotContains(response, "data-v4-lesson=")
