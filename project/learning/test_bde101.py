from django.test import SimpleTestCase, override_settings
from django.urls import reverse

from .bde101 import curriculum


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

    def test_overview_and_access_boundary(self):
        url = reverse("public_learning:bde101_home")
        response = self.client.get(url, HTTP_HOST=HOST)
        self.assertContains(response, "BDE101 — Backend Development Foundations")
        self.assertContains(response, "data-module-id=", count=10)
        self.assertContains(response, "data-lesson-id=", count=69)
        self.assertContains(response, "Curriculum preview.")
        self.assertContains(response, "Lesson notes, laboratories, assessment delivery and enrolment are not yet available.")
        self.assertEqual(response["X-Robots-Tag"], "noindex, follow")
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url, HTTP_HOST=HOST).status_code, 405)

    @override_settings(BIH_PUBLIC_LEARNING_ENABLED=False)
    def test_disabled(self):
        self.assertEqual(self.client.get(reverse("public_learning:bde101_home"), HTTP_HOST=HOST).status_code, 404)
