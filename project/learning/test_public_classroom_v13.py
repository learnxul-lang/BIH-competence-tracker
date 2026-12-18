from django.test import SimpleTestCase, override_settings
from django.urls import reverse

HOST = "learn.beaconinnovationhub.co.za"

@override_settings(ALLOWED_HOSTS=[HOST, "testserver"], BIH_PUBLIC_LEARNING_ENABLED=True,
                   BIH_PUBLIC_LEARNING_PREVIEW=True, ENVIRONMENT="test")
class PublicClassroomV13Tests(SimpleTestCase):
    def test_public_host_only(self):
        routes = [("guest_home", []), ("guest_unit", ["lab-06"]),
                  ("guest_professional", ["df005"]), ("guest_sql", ["sql-01"])]
        for name, args in routes:
            url = reverse("public_learning:" + name, args=args)
            response = self.client.get(url, HTTP_HOST=HOST)
            self.assertContains(response, "public-classroom-v13")
            self.assertContains(response, "data-pc-focus")
            self.assertContains(response, "public_classroom_v13.css")
            self.assertContains(response, "data-rp-dialog")
            self.assertContains(response, "data-pc-lesson-heading", count=1)
            self.assertContains(response, "academic_reader_v153.css")
            self.assertContains(response, "simulation_v154.css")
            self.assertContains(response, "learning-components-v155.css")
            self.assertContains(response, "data-bl-shared-footer", count=1)
            self.assertContains(response, "data-bl-lesson-nav", count=1)
            self.assertNotContains(self.client.get(url), "learning-components-v155.css")
            self.assertNotContains(self.client.get(url), "simulation_v154.css")
            self.assertContains(response, "academic_reader_v153.js")
            self.assertNotContains(self.client.get(url), "data-pc-lesson-heading")
            self.assertContains(response, "pc-icon-header")
            self.assertContains(response, "data-pc-contents-dialog")
            self.assertNotContains(response, 'class="main-header site-public-header"')
            self.assertContains(response, "reading_preferences.js")
            self.assertNotContains(self.client.get(url), "data-rp-dialog")
            self.assertNotContains(self.client.get(url), "data-pc-focus")
        protected = reverse("public_learning:guest_unit", args=["lab-06"]) + "?stage=practice"
        self.assertEqual(self.client.get(protected, HTTP_HOST=HOST).status_code, 302)
