from django.test import SimpleTestCase, override_settings
from django.urls import reverse

HOST = "learn.beaconinnovationhub.co.za"

@override_settings(ALLOWED_HOSTS=[HOST, "testserver"], BIH_PUBLIC_LEARNING_ENABLED=True,
                   BIH_PUBLIC_LEARNING_PREVIEW=True, ENVIRONMENT="test")
class LearningNavigationTests(SimpleTestCase):
    def test_public_branding_and_account_navigation(self):
        for path in ("/", "/fields/", "/fields/data-science/", "/login/", "/register/", "/password-reset/"):
            with self.subTest(path=path):
                response = self.client.get(path, HTTP_HOST=HOST)
                self.assertContains(response, "data-learning-navigation", count=1)
                self.assertContains(response, "BIH Learning home")
                self.assertContains(response, "Account menu")
                self.assertContains(response, ">Sign in</a>")
                self.assertNotContains(response, 'class="main-header site-public-header"')
        for path in ("/login/", "/register/", "/password-reset/"):
            self.assertNotContains(self.client.get(path), "data-learning-navigation")

    def test_consolidated_routes_use_current_navigation(self):
        for path in ("/learn/", "/learn/python-for-data/", "/courses/common-data-foundations/"):
            response = self.client.get(path, HTTP_HOST=HOST, follow=True)
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.redirect_chain)
            self.assertTrue(b"data-learning-navigation" in response.content or b"pc-icon-header" in response.content)
