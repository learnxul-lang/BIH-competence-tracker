from django.test import SimpleTestCase, override_settings
from django.urls import reverse
from .public_learning import catalogue, ROOT
import hashlib


class PublicLearningTests(SimpleTestCase):
    def setUp(self):
        self.lesson = reverse("public_learning:lesson",
                              args=["understanding-data", "discrete-and-continuous-data"])

    @override_settings(BIH_PUBLIC_LEARNING_ENABLED=False)
    def test_disabled_by_default_boundary(self):
        self.assertEqual(self.client.get(reverse("public_learning:home")).status_code, 404)

    @override_settings(BIH_PUBLIC_LEARNING_ENABLED=True, BIH_PUBLIC_LEARNING_PREVIEW=True,
                       ENVIRONMENT="test")
    def test_anonymous_teaching_preview(self):
        result = self.client.get(self.lesson)
        self.assertContains(result, "Discrete and Continuous Data")
        self.assertContains(result, "Explore counting and measurement")
        self.assertNotContains(result, "assessor_tests")
        self.assertNotContains(result, "pyodide")
        self.assertEqual(result["X-Robots-Tag"], "noindex, nofollow")
        self.assertEqual(result["Cache-Control"], "no-store")
        self.assertContains(self.client.get(reverse("public_learning:course")), self.lesson)

    @override_settings(BIH_PUBLIC_LEARNING_ENABLED=True, BIH_PUBLIC_LEARNING_PREVIEW=True,
                       ENVIRONMENT="production")
    def test_pending_not_published_in_production(self):
        self.assertEqual(self.client.get(self.lesson).status_code, 404)

    @override_settings(BIH_PUBLIC_LEARNING_ENABLED=True, BIH_PUBLIC_LEARNING_PREVIEW=True,
                       ENVIRONMENT="test")
    def test_public_read_only(self):
        self.assertEqual(self.client.post(self.lesson, {}).status_code, 405)
        self.assertEqual(self.client.get("/learn/python-for-data/unknown/unknown/").status_code, 404)

    def test_pinned_blob(self):
        item = catalogue()["lessons"][0]
        data = (ROOT / item["file"]).read_bytes()
        digest = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data,
                              usedforsecurity=False).hexdigest()
        self.assertEqual(digest, item["blob_sha"])

    def test_anonymous_private_endpoints_still_require_login(self):
        for name in ("foundation_v3_home", "python_studio", "python_frame", "grading_inbox"):
            result = self.client.get(reverse("learning:" + name))
            self.assertEqual(result.status_code, 302, name)
            self.assertIn("/login/", result["Location"])
