from django.test import SimpleTestCase, override_settings
from django.urls import reverse
from unittest.mock import patch

from learning.guest_foundations import navigation
from .test_learning_home import HOST

@override_settings(ALLOWED_HOSTS=[HOST, "testserver"], BIH_PUBLIC_LEARNING_ENABLED=True,
                   BIH_PUBLIC_LEARNING_PREVIEW=True, ENVIRONMENT="test")
class CoursePathwayTests(SimpleTestCase):
    def test_exact_public_outline_and_access(self):
        url = reverse("users:course_pathway")
        with patch("learning.foundation_expanded.private_pack", side_effect=AssertionError("private pack loaded")), patch("learning.v22_source.private_pack", side_effect=AssertionError("private pack loaded")):
            response = self.client.get(url, HTTP_HOST=HOST)
            self.assertRedirects(response, reverse("public_learning:guest_home"), status_code=301, fetch_redirect_response=False)
            response = self.client.get(reverse("public_learning:guest_home"), HTTP_HOST=HOST)
            self.assertTemplateUsed(response, "foundation_topic.html")
            self.assertContains(response, "data-course-module=", count=13)
            for module in navigation():
                if module["capstone"]:
                    self.assertContains(response, "Final Capstone Assessment")
                    continue
                self.assertContains(response, f'data-course-module="{module["number"]}"')
                for row in module["units"]:
                    if row.get("url") and row.get("key") != "source-overview":
                        self.assertContains(response, row["url"])
            self.assertNotContains(response, 'name="action"')
            self.assertNotContains(response, "/v22-source-runtime/")
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url, HTTP_HOST=HOST).status_code, 405)
        self.assertTemplateUsed(self.client.get(reverse("public_learning:guest_home")), "foundation_topic.html")

    @override_settings(BIH_PUBLIC_LEARNING_ENABLED=False)
    def test_disabled_course_not_exposed(self):
        self.assertEqual(self.client.get(reverse("users:course_pathway"), HTTP_HOST=HOST).status_code, 404)
