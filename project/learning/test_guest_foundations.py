from django.test import SimpleTestCase, override_settings
from django.urls import reverse

from .public_learning import published_lessons
from .df_professional import KEYS
from .sql_mastery import lessons


@override_settings(BIH_PUBLIC_LEARNING_ENABLED=True, BIH_PUBLIC_LEARNING_PREVIEW=True,
                   ENVIRONMENT="test", BIH_V4_ANALYTICS_ENABLED=False)
class GuestFoundationsTests(SimpleTestCase):
    def test_public_discovery_and_all_teaching_routes(self):
        hub = reverse("public_learning:guest_home")
        self.assertContains(self.client.get(reverse("users:home")), hub)
        self.assertContains(self.client.get(reverse("users:login")), hub)
        self.assertRedirects(self.client.get(reverse("learning:foundation_v3_home")), hub)
        response = self.client.get(hub)
        self.assertContains(response, "Common Data Foundations")
        for item in published_lessons():
            url = reverse("public_learning:lesson", args=[item["module"], item["slug"]])
            self.assertContains(response, url)
            self.assertContains(self.client.get(url), item["title"])
        for key in KEYS:
            url = reverse("public_learning:guest_professional", args=[key])
            self.assertContains(response, url)
            result = self.client.get(url)
            self.assertEqual(result.status_code, 200)
            self.assertNotContains(result, 'data-df-visual="quiz"')
            self.assertNotContains(result, "assessor_tests")
            self.assertEqual(self.client.post(url, {}).status_code, 405)
        for row in lessons():
            url = reverse("public_learning:guest_sql", args=[row["id"]])
            result = self.client.get(url)
            self.assertContains(result, row["title"])
            self.assertContains(result, 'id="sql-visuals"')
            self.assertNotContains(result, "Independent practice")
            self.assertNotContains(result, "engineering-runner")
            self.assertEqual(self.client.post(url, {}).status_code, 405)
        self.assertEqual(self.client.post(hub, {}).status_code, 405)
        self.assertEqual(self.client.get(reverse("public_learning:guest_sql", args=["unknown"])).status_code, 404)
        self.assertEqual(self.client.get(reverse("public_learning:guest_professional", args=["unknown"])).status_code, 404)

    def test_member_assessment_boundaries(self):
        routes = [
            reverse("learning:foundation_v3", args=["lab-01"]) + "?stage=practice",
            reverse("learning:foundation_v3", args=["lab-01"]) + "?stage=lab",
            reverse("learning:foundation_v3", args=["lab-01"]) + "?stage=results",
            reverse("learning:v22_source_runtime", args=["lab-01"]),
            reverse("learning:foundation_v3_bank"),
            reverse("learning:df_laboratories", args=["df001"]),
            reverse("learning:python_studio"),
            reverse("learning:grading_inbox"),
            reverse("v4learning:practice"),
        ]
        for url in routes:
            self.assertEqual(self.client.get(url).status_code, 302, url)
            self.assertIn("/login/", self.client.get(url)["Location"])
        self.assertIn("/login/", self.client.post(reverse("learning:foundation_v3", args=["lab-01"]), {})["Location"])
