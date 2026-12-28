from django.test import SimpleTestCase, TestCase, override_settings
from django.contrib.auth import get_user_model
from django.urls import reverse

HOST = "learn.beaconinnovationhub.co.za"

@override_settings(ALLOWED_HOSTS=[HOST, "testserver"], BIH_PUBLIC_LEARNING_ENABLED=True)
class LearningHomeTests(SimpleTestCase):
    def test_subdomain_only_and_public_navigation(self):
        response = self.client.get("/", HTTP_HOST=HOST)
        self.assertTemplateUsed(response, "learning_home.html")
        self.assertContains(response, "data-living-circuit")
        self.assertContains(response, "data-learning-field", count=10)
        self.assertContains(response, "images/bih-logo.svg")
        self.assertNotContains(response, reverse("public_learning:guest_home"))
        self.assertNotContains(response, reverse("users:course_pathway"))
        self.assertContains(response, reverse("users:learning_library"))
        self.assertContains(response, reverse("users:login"))
        self.assertContains(response, reverse("users:register"))
        self.assertContains(response, "Public course not yet published", count=6)
        self.assertContains(response, "Curriculum available · Lessons in development", count=1)
        self.assertContains(response, reverse("users:learning_field", args=["data-science"]))
        original = self.client.get("/")
        self.assertTemplateUsed(original, "home.html")
        self.assertNotContains(original, "data-living-circuit")

    @override_settings(BIH_PUBLIC_LEARNING_ENABLED=False)
    def test_unpublished_course_not_advertised(self):
        response = self.client.get("/", HTTP_HOST=HOST)
        self.assertNotContains(response, reverse("public_learning:guest_home"))
        self.assertContains(response, "Public course not yet published", count=10)

@override_settings(ALLOWED_HOSTS=[HOST, "testserver"])
class LearningHomeMemberTests(TestCase):
    def test_authenticated_member_keeps_existing_home(self):
        user = get_user_model().objects.create_user(username="learning-home-member")
        self.client.force_login(user)
        self.assertTemplateUsed(self.client.get("/", HTTP_HOST=HOST), "home.html")
