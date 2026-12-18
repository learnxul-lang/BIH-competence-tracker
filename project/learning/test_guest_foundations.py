from django.test import SimpleTestCase, override_settings
from django.urls import reverse
from unittest.mock import patch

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
        from .route_consolidation import lesson_target
        from urllib.parse import urlsplit
        rows = published_lessons()
        approved = {row["id"] for row in rows}
        for item in rows:
            url = reverse("public_learning:lesson", args=[item["module"], item["slug"]])
            target = lesson_target(item, approved)
            self.assertNotContains(response, url)
            self.assertRedirects(self.client.get(url), target, status_code=301, fetch_redirect_response=False)
            self.assertContains(self.client.get(urlsplit(target).path), item["id"])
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

    def test_shared_read_only_classroom(self):
        with patch("learning.foundation_expanded.private_pack", side_effect=AssertionError("private pack loaded")), patch("learning.v22_source.private_pack", side_effect=AssertionError("private pack loaded")):
            hub = self.client.get(reverse("public_learning:guest_home"))
            self.assertTemplateUsed(hub, "foundation_topic.html")
            self.assertTemplateUsed(hub, "unified_course_contents.html")
            for number in range(12):
                self.assertContains(hub, f'data-course-module="{number:02}"')
            for number in range(1, 35):
                url = reverse("public_learning:guest_unit", args=[f"lab-{number:02}"])
                result = self.client.get(url)
                self.assertEqual(result.status_code, 200, url)
                self.assertTemplateUsed(result, "foundation_v3_workspace.html")
                self.assertContains(result, 'data-classroom-note')
                self.assertNotContains(result, 'data-practice-question')
                self.assertNotContains(result, 'data-v5-independent-practice')
                self.assertNotContains(result, 'name="action"')
                self.assertNotContains(result, '/v22-source-runtime/')
                self.assertEqual(self.client.post(url, {}).status_code, 405)
                for stage in ("demo", "practice", "lab", "results"):
                    response = self.client.get(url + "?stage=" + stage)
                    self.assertEqual(response.status_code, 302)
                    self.assertIn("/login/", response["Location"])
            dictionary = self.client.get(reverse("public_learning:guest_unit", args=["lab-06"]))
            self.assertTemplateUsed(dictionary, "dictionaries_nested_lesson.html")
            self.assertContains(dictionary, "data-dn-lesson")
        self.assertTemplateUsed(self.client.get(reverse("public_learning:guest_professional", args=["df005"])), "df_professional.html")
        self.assertTemplateUsed(self.client.get(reverse("public_learning:guest_sql", args=["sql-01"])), "sql_mastery.html")
        self.assertEqual(self.client.get(reverse("public_learning:guest_unit", args=["phase-1"])).status_code, 404)
        self.assertEqual(self.client.get(reverse("public_learning:guest_topic", args=["source-lab-09"])).status_code, 404)

    @override_settings(BIH_PUBLIC_LEARNING_ENABLED=False)
    def test_unapproved_core_unit_is_not_public(self):
        self.assertEqual(self.client.get(reverse("public_learning:guest_unit", args=["lab-06"])).status_code, 404)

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
