"""V5 review release must not alter official assessment identities or writes."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .curriculum_v5 import core_review, professional_review, teaching_depth
from .cdf_review import bank, v5_bank, mock
from .foundation_v3 import units, VERSION, THRESHOLD, PASS_MARK
from .df_laboratories import catalogue
from .sql_mastery import lab_catalogue, alignment_catalogue
from .models import FoundationPracticeAttempt, FoundationUnitProgress, LessonSubmission, SubmissionGrade
from users.models import User_Registration_Table


class CurriculumV5Tests(TestCase):
    def test_catalogue_coverage_and_original_questions(self):
        official = {u["key"]: u for u in units() if u["kind"] == "lab"}
        drafts = core_review()
        self.assertEqual(set(official), set(drafts))
        questions = [q for r in drafts.values() for q in r["practice"]]
        self.assertEqual(len(questions), 102)
        self.assertEqual(len({q["id"] for q in questions}), 102)
        old_prompts = {q["prompt"] for u in official.values() for q in u["questions"]}
        self.assertTrue(old_prompts.isdisjoint(q["prompt"] for q in questions))
        self.assertEqual(sum(len(u["questions"]) for u in official.values()), 188)
        self.assertEqual(sum(len(u["tests"]) for u in official.values()), 102)
        self.assertEqual((THRESHOLD, PASS_MARK), (80, 65))
        self.assertEqual(VERSION, "v3-2026-12-11")
        p = professional_review()
        self.assertEqual({r["id"] for r in p["labs"]}, {r["id"] for r in catalogue()[1]})
        self.assertEqual({r["id"] for r in p["sql_labs"]},
                         {r["id"] for r in lab_catalogue()[1] + alignment_catalogue()[1]})
        self.assertEqual(len(p["phase_assessments"]), 6)
        self.assertEqual(len(teaching_depth()), 15)

    def test_professional_bank_version_and_mocks(self):
        old, new = bank(), v5_bank()
        self.assertEqual(len(old), 400)
        self.assertEqual(len(new), 400)
        self.assertEqual([q for q in old if q["type"] == "Conceptual"],
                         [q for q in new if q["type"] == "Conceptual"])
        fresh = [q for q in new if q["type"] != "Conceptual"]
        self.assertEqual(len(fresh), 200)
        self.assertTrue({q["prompt"] for q in old}.isdisjoint(q["prompt"] for q in fresh))
        all_ids = [q["id"] for i in range(1, 6) for q in mock(i, "v5")]
        self.assertEqual(len(all_ids), len(set(all_ids)))
        self.assertEqual(len(all_ids), 400)
        self.assertTrue(all(len(mock(i, "original")) == len(mock(i, "v5")) == 80 for i in range(1, 6)))

    def test_review_gets_do_not_write_records(self):
        admin = get_user_model().objects.create_superuser(username="v5-review-admin")
        self.client.force_login(admin)
        for key in ("lab-01", "lab-08", "lab-25", "lab-34"):
            url = reverse("learning:foundation_v3", args=[key])
            page = self.client.get(url, {"stage": "practice"})
            self.assertContains(page, "data-v5-independent-practice")
            self.assertEqual(len(page.context["v5_independent_practice"]), 3)
            self.assertContains(self.client.get(url, {"stage": "lab"}), "data-v5-lab-review")
        self.assertContains(self.client.get(reverse("learning:df_laboratory", args=["df005", "df005-l01"])),
                            "data-v5-lab-review")
        self.assertContains(self.client.get(reverse("learning:sql_lab", args=["sql-l04"])),
                            "data-v5-lab-review")
        self.assertContains(self.client.get(reverse("learning:foundation_v3", args=["capstone"]),
                                            {"stage":"lab"}), "data-v5-milestone-review")
        for model in (FoundationPracticeAttempt, FoundationUnitProgress, LessonSubmission, SubmissionGrade):
            self.assertEqual(model.objects.count(), 0)

    def test_draft_proposals_not_visible_to_ordinary_learners(self):
        learner = get_user_model().objects.create_user(username="v5-review-learner")
        User_Registration_Table.objects.create(user=learner, active_status="approved", study_path="DS")
        self.client.force_login(learner)
        page = self.client.get(reverse("learning:df_laboratory", args=["df005","df005-l01"]))
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, "data-v5-lab-review")
