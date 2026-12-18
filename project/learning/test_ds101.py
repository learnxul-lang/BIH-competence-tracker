from django.test import SimpleTestCase, override_settings
from django.urls import reverse
from .ds101 import lessons

HOST = "learn.beaconinnovationhub.co.za"

@override_settings(ALLOWED_HOSTS=[HOST, "testserver"], BIH_PUBLIC_LEARNING_ENABLED=True)
class DS101PublicTests(SimpleTestCase):
    def test_public_module_and_all_simulations(self):
        rows = lessons()
        self.assertEqual(len(rows), 5)
        self.assertEqual([c["simulation"] for r in rows for c in r["chunks"] if c["simulation"]], list(range(1, 12)))
        home = self.client.get(reverse("public_learning:ds101_home"), HTTP_HOST=HOST)
        self.assertContains(home, "DS101")
        for r in rows:
            response = self.client.get(reverse("public_learning:ds101_lesson", args=[r["key"]]), HTTP_HOST=HOST)
            self.assertContains(response, r["title"])
            self.assertNotContains(response, "Marking guide")
            self.assertNotContains(response, "Practice questions and answers (25)")
            self.assertNotContains(response, "DS101-LAB004")
            self.assertContains(response, "data-ds101=", count=sum(bool(c["simulation"]) for c in r["chunks"]))
            self.assertIn("no-store", response["Cache-Control"])
            self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")
    def test_boundaries(self):
        url = reverse("public_learning:ds101_home")
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url, HTTP_HOST=HOST).status_code, 405)
        self.assertEqual(self.client.get(reverse("public_learning:ds101_lesson", args=["unknown"]), HTTP_HOST=HOST).status_code, 404)
        with self.settings(BIH_PUBLIC_LEARNING_ENABLED=False):
            self.assertEqual(self.client.get(url, HTTP_HOST=HOST).status_code, 404)
