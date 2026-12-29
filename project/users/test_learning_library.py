from django.test import SimpleTestCase, override_settings
from django.urls import reverse
from django.utils.html import escape

from .learning_library import FIELDS
from .test_learning_home import HOST

@override_settings(ALLOWED_HOSTS=[HOST, "testserver"], BIH_PUBLIC_LEARNING_ENABLED=True)
class LearningLibraryTests(SimpleTestCase):
    def get(self, field=None, **params):
        url = reverse("users:learning_field", args=[field]) if field else reverse("users:learning_library")
        return self.client.get(url, params, HTTP_HOST=HOST)

    def test_all_fields_and_single_shared_course(self):
        for field in FIELDS:
            with self.subTest(field=field["slug"]):
                response = self.get(field["slug"])
                self.assertContains(response, f'<h1>{escape(field["name"])}</h1>', html=True)
                self.assertContains(response, 'data-course-card', count=int(field["foundation"]) + 2 * int(field["slug"] == "data-science") + int(field["slug"] == "back-end"))
                if field["foundation"]:
                    self.assertContains(response, reverse("public_learning:guest_home"))
                    self.assertNotContains(response, reverse("users:course_pathway"))
                    self.assertContains(response, 'href="' + reverse("public_learning:guest_home") + '"', count=1)
                    self.assertContains(response, "34 core labs · Member access")
                elif field["slug"] == "back-end":
                    self.assertContains(response, reverse("public_learning:bde101_home"))
                    self.assertContains(response, "Open course")
                    self.assertContains(response, "65 of 69 lessons available")
                    self.assertContains(response, "Modules 00–08 available")
                    self.assertNotContains(response, "core labs")
                else:
                    self.assertContains(response, "No public courses published yet")
        self.assertContains(self.get(), "data-course-card", count=4)

    def test_search_filter_and_empty_states(self):
        self.assertContains(self.get("data-science", q="python SQL", category="foundation"), "data-course-card", count=1)
        self.assertContains(self.get("data-science", q="not-a-course"), "No matching courses")
        self.assertContains(self.get(category="specialisation"), reverse("public_learning:ds101_home"))
        self.assertContains(self.get(category="specialisation", choose_category="all"), "data-course-card", count=4)
        self.assertContains(self.get(category="unknown"), "data-course-card", count=4)
        self.assertEqual(self.get("unknown").status_code, 404)
        self.assertEqual(self.client.get(reverse("users:learning_library")).status_code, 404)
        self.assertNotContains(self.get(q="<script>alert(1)</script>"), "<script>alert(1)</script>")

    @override_settings(BIH_PUBLIC_LEARNING_ENABLED=False)
    def test_disabled_course_not_listed(self):
        response = self.get()
        self.assertNotContains(response, "data-course-card")
        self.assertNotContains(response, reverse("public_learning:guest_home"))

    def test_ds201_teaching_release_is_listed_without_lab_activation(self):
        from learning.ds201 import curriculum, MODULE_SOURCES
        from learning.ds201_lab_access import FLAG
        self.assertEqual(sum(len(curriculum(n)["lessons"]) for n in MODULE_SOURCES), 62)
        with self.settings(**{FLAG: False}):
            response = self.get("data-science", category="specialisation")
            self.assertContains(response, "DS201 — Statistics &amp; Exploratory Data Analysis")
            self.assertContains(response, reverse("public_learning:ds201_home"))
            self.assertContains(response, "62 of 62 lessons available")
            self.assertContains(response, "Modules 00–07 available")
            self.assertNotContains(response, reverse("public_learning:ds201_lab_index"))
            self.assertNotContains(self.get("data-analytics"), reverse("public_learning:ds201_home"))
            self.assertNotContains(self.get("data-engineering"), reverse("public_learning:ds201_home"))
            self.assertContains(self.get("data-science", q="DS201"), "data-course-card", count=1)
            home = self.client.get(reverse("public_learning:ds201_home"), HTTP_HOST=HOST)
            self.assertContains(home, "public teaching release")
            self.assertNotContains(home, reverse("public_learning:ds201_lab_index"))
            self.assertEqual(self.client.get(reverse("public_learning:ds201_lab_index"), HTTP_HOST=HOST).status_code, 404)

    def test_ds101_regression_art_is_exclusive_to_its_card(self):
        import re
        response = self.get("data-science")
        cards = re.findall(r'<article class="cl-course" data-course-card>([\s\S]*?)</article>', response.content.decode())
        self.assertEqual(len(cards), 3)
        cdf = next(card for card in cards if reverse("public_learning:guest_home") in card)
        ds101 = next(card for card in cards if reverse("public_learning:ds101_home") in card)
        self.assertIn('class="cl-bars"', cdf)
        self.assertIn('class="cl-trend"', cdf)
        self.assertIn('d="M32 77 74 60 116 66 158 42 200 50 242 25 284 14"', cdf)
        self.assertNotIn("cl-ds101-regression", cdf)
        self.assertIn('class="cl-ds101-regression"', ds101)
        self.assertIn('class="cl-regression-fit"', ds101)
        self.assertEqual(ds101.count("<circle "), 35)
        self.assertNotIn('class="cl-bars"', ds101)
        self.assertNotIn('class="cl-trend"', ds101)
        self.assertNotContains(self.get("data-analytics"), "cl-ds101-regression")
        self.assertNotContains(self.get("data-engineering"), "cl-ds101-regression")
