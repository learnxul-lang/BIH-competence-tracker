from urllib.parse import urlsplit
from django.test import SimpleTestCase, override_settings
from django.urls import reverse
from .public_learning import catalogue, published_lessons
from .route_consolidation import lesson_target


@override_settings(BIH_PUBLIC_LEARNING_ENABLED=True, BIH_PUBLIC_LEARNING_PREVIEW=True,
                   BIH_V4_ANALYTICS_ENABLED=False, ENVIRONMENT="test")
class ConsolidationTests(SimpleTestCase):
    def test_legacy_routes_and_query_parameters(self):
        self.assertRedirects(self.client.get("/learn/"), "/", status_code=301, fetch_redirect_response=False)
        self.assertRedirects(self.client.get("/learn/python-for-data/"), reverse("public_learning:guest_home"), status_code=301, fetch_redirect_response=False)
        self.assertRedirects(self.client.get("/learning/foundation-v3/lab-06/?stage=practice&v5_preview=1"),
                             "/learning/foundation/lab-06/?stage=practice&v5_preview=1", status_code=301, fetch_redirect_response=False)
        self.assertEqual(self.client.get("/learning/foundation/lab-06/?stage=practice").status_code, 302)
        self.assertEqual(self.client.get("/learn/python-for-data/unknown/").status_code, 404)

    def test_all_legacy_lesson_and_module_targets(self):
        rows = published_lessons()
        approved = {row["id"] for row in rows}
        self.assertEqual(len(rows), 43)
        for row in rows:
            target = lesson_target(row, approved)
            old = reverse("public_learning:lesson", args=[row["module"], row["slug"]])
            self.assertRedirects(self.client.get(old), target, status_code=301, fetch_redirect_response=False)
            self.assertEqual(self.client.get(urlsplit(target).path).status_code, 200)
            self.assertEqual(self.client.post(old).status_code, 405)
        for module in {row["module"] for row in rows}:
            old = reverse("public_learning:module", args=[module])
            self.assertEqual(self.client.get(old, follow=True).status_code, 200)

    def test_partial_approval_keeps_only_approved_note_public(self):
        row = next(row for row in catalogue()["lessons"] if row["id"] == "v4-02-arrays-and-vectorisation")
        with override_settings(BIH_PUBLIC_LEARNING_PREVIEW=False,
                               BIH_PUBLIC_LEARNING_APPROVED_REVISION=catalogue()["blob_sha"],
                               BIH_PUBLIC_LEARNING_APPROVED_LESSONS=row["id"]):
            target = reverse("public_learning:guest_published_lesson", args=[row["id"]])
            old = reverse("public_learning:lesson", args=[row["module"], row["slug"]])
            self.assertRedirects(self.client.get(old), target, status_code=301, fetch_redirect_response=False)
            response = self.client.get(target)
            self.assertTemplateUsed(response, "foundation_topic.html")
            self.assertContains(response, row["id"])
            self.assertNotContains(response, "v4-02-dimensions-and-properties")
            self.assertEqual(self.client.get(reverse("public_learning:guest_unit", args=["lab-09"])).status_code, 404)
            self.assertEqual(self.client.get(reverse("public_learning:guest_published_lesson", args=["v4-02-dimensions-and-properties"])).status_code, 404)
