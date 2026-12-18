import json
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from users.models import User_Registration_Table
from .foundation_v3 import VERSION, REVISION, LESSON_KEY, activity_key, units, exercise_defaults
from .lab01_challenge import EXTRA_CASES, STARTER, attempt_defaults
from .models import FoundationPracticeAttempt, LessonSubmission, PythonExercise


class Lab01ChallengeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="lab01-challenge")
        User_Registration_Table.objects.create(user=self.user, active_status="approved", study_path="DS")
        self.client.force_login(self.user)
        self.unit = units()[0]
        self.url = reverse("learning:foundation_v3", args=["lab-01"])
        self.client.post(self.url, {"version": VERSION, "action": "learn"})
        self.client.post(self.url, {"version": VERSION, "action": "demo"})
        answers = {q["id"]: json.dumps(q["answer"]) if q["kind"] == "output" else q["answer"]
                   for q in self.unit["questions"]}
        self.assertEqual(self.client.post(self.url, {"version": VERSION, "action": "practice", **answers}).status_code, 302)

    def post(self, action, **kwargs):
        return self.client.post(self.url, {"version": VERSION, "action": action, "attempt": "1", **kwargs})

    def legacy(self, status="draft"):
        key = activity_key("lab-01", 1)
        exercise = PythonExercise.objects.create(lesson_key=LESSON_KEY, revision=REVISION,
            activity_key=key, **exercise_defaults(self.unit))
        return LessonSubmission.objects.create(user=self.user, lesson_key=LESSON_KEY, revision=REVISION,
            activity_key=key, activity_title=self.unit["title"], lesson_title="Common Data Foundations",
            python_exercise=exercise, answer="original code", practice_report="old report", status=status)

    def test_new_attempt_has_seven_cases_and_pinned_contract(self):
        response = self.client.get(self.url, {"stage": "lab"})
        self.assertContains(response, "data-lab01-challenge")
        self.assertContains(response, "prepare_record")
        self.assertEqual(len(response.context["cases"]), 7)
        self.assertEqual(self.post("draft", answer=STARTER).status_code, 302)
        record = LessonSubmission.objects.get(user=self.user)
        self.assertEqual(record.python_exercise.starter, STARTER)
        self.assertEqual(len(record.python_exercise.public_tests), 7)
        self.assertEqual(FoundationPracticeAttempt.objects.get(user=self.user).total, 6)

    def test_legacy_draft_preserved_until_explicit_upgrade(self):
        record = self.legacy()
        original = record.python_exercise
        response = self.client.get(self.url, {"stage": "lab"})
        self.assertContains(response, "Upgrade to challenge")
        self.assertEqual(len(response.context["cases"]), 3)
        self.assertEqual(self.post("upgrade_lab", answer="edited code").status_code, 302)
        record.refresh_from_db()
        original.refresh_from_db()
        self.assertEqual(record.answer, "edited code")
        self.assertEqual(record.practice_report, "")
        self.assertNotEqual(record.python_exercise_id, original.pk)
        self.assertEqual(len(original.public_tests), 3)
        self.assertEqual(len(record.python_exercise.public_tests), 7)
        self.assertEqual(self.post("upgrade_lab", answer="edited code").status_code, 409)

    def test_submitted_legacy_contract_is_not_replaced(self):
        record = self.legacy(status="submitted")
        original = record.python_exercise_id
        self.assertEqual(self.post("upgrade_lab", answer="changed").status_code, 409)
        record.refresh_from_db()
        self.assertEqual(record.python_exercise_id, original)
        self.assertEqual(record.answer, "original code")

    def test_inventory_fixtures_match_independent_reference(self):
        def normalize(count, rate, name, active):
            return dict(count=int(count), rate=float(rate), name=name.strip(),
                active=active.strip().lower() == "true", total=round(int(count)*float(rate), 2))
        for case in EXTRA_CASES:
            result = normalize(*case["args"])
            self.assertEqual(result, case["expected"])
            self.assertIs(type(result["count"]), int)
            self.assertIs(type(result["rate"]), float)
            self.assertIs(type(result["active"]), bool)
            self.assertIs(type(result["total"]), float)
        self.assertEqual(len(attempt_defaults(self.unit)["public_tests"]), 7)
        self.assertEqual(len(self.unit["tests"]), 3)
