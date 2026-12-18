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
                self.assertContains(response, 'data-course-card', count=int(field["foundation"]) + int(field["slug"] == "data-science"))
                if field["foundation"]:
                    self.assertContains(response, reverse("public_learning:guest_home"))
                    self.assertNotContains(response, reverse("users:course_pathway"))
                    self.assertContains(response, 'href="' + reverse("public_learning:guest_home") + '"', count=1)
                    self.assertContains(response, "34 core labs · Member access")
                else:
                    self.assertContains(response, "No public courses published yet")
        self.assertContains(self.get(), "data-course-card", count=2)

    def test_search_filter_and_empty_states(self):
        self.assertContains(self.get("data-science", q="python SQL", category="foundation"), "data-course-card", count=1)
        self.assertContains(self.get("data-science", q="not-a-course"), "No matching courses")
        self.assertContains(self.get(category="specialisation"), reverse("public_learning:ds101_home"))
        self.assertContains(self.get(category="specialisation", choose_category="all"), "data-course-card", count=2)
        self.assertContains(self.get(category="unknown"), "data-course-card", count=2)
        self.assertEqual(self.get("unknown").status_code, 404)
        self.assertEqual(self.client.get(reverse("users:learning_library")).status_code, 404)
        self.assertNotContains(self.get(q="<script>alert(1)</script>"), "<script>alert(1)</script>")

    @override_settings(BIH_PUBLIC_LEARNING_ENABLED=False)
    def test_disabled_course_not_listed(self):
        response = self.get()
        self.assertNotContains(response, "data-course-card")
        self.assertNotContains(response, reverse("public_learning:guest_home"))
