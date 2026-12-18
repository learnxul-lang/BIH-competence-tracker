from django.contrib.auth.models import User
from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse
from .foundation_v3 import curriculum


class DictionariesNestedLessonTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_superuser(username="dictionaries-lesson-review"))

    def test_nine_visual_aids_and_full_explanations(self):
        response = self.client.get(reverse("learning:foundation_v3", args=["lab-06"]), {"stage": "learn"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "data-dn-sim=", count=9)
        for name in ("locker", "phone", "stock", "bag", "nested", "fridge", "basket", "checkout", "school"):
            self.assertContains(response, f'data-dn-sim="{name}"')
        for phrase in ("Interactive school locker", "Interactive stationery shop",
                       "Explore the contents of a backpack", "Nested access simulator",
                       "Interactive refrigerator", "Supermarket basket simulator",
                       "Supermarket checkout simulation", "School data hierarchy",
                       "148.46", "KeyError"):
            self.assertContains(response, phrase)
        if response.context.get("expanded_notes"):
            self.assertContains(response, "<summary>Original course reference and reinforcement</summary>", html=True)
        else:
            self.assertContains(response, "Review collections if needed")
        for asset in ("learning/dictionaries_nested.css", "learning/dictionaries_nested.js"):
            self.assertIsNotNone(finders.find(asset))
            self.assertContains(response, asset)

    def test_assets_only_in_lab06_learn_and_original_contract_retained(self):
        url = reverse("learning:foundation_v3", args=["lab-06"])
        for stage in ("demo", "practice", "lab"):
            response = self.client.get(url, {"stage": stage})
            self.assertEqual(response.status_code, 200)
            self.assertNotContains(response, "data-dn-lesson")
            self.assertNotContains(response, "learning/dictionaries_nested.js")
        response = self.client.get(reverse("learning:foundation_v3", args=["lab-05"]), {"stage": "learn"})
        self.assertNotContains(response, "data-dn-lesson")
        unit = next(lab for lab in curriculum()["labs"] if lab["id"] == "06")
        self.assertEqual(unit["task"], "Return counts by team from records containing a team field.")
        self.assertEqual(len(unit["tests"]), 3)
