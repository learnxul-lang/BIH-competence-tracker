from django.test import SimpleTestCase, override_settings

@override_settings(ROOT_URLCONF="project.preview_urls", MIDDLEWARE=[
    "project.preview_views.ReadOnlyPreviewMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
], SESSION_ENGINE="django.contrib.sessions.backends.signed_cookies")
class PreviewTests(SimpleTestCase):
    def test_pages_without_database(self):
        for path in ("/", "/login/", "/register/", "/preview/dashboard/", "/preview/approval/"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "Read-only engineering preview")

    def test_real_routes_and_writes_disabled(self):
        self.assertEqual(self.client.post("/register/").status_code, 405)
        self.assertEqual(self.client.get("/admin/").status_code, 404)
        self.assertEqual(self.client.get("/dashboard/participant/").status_code, 404)
