from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from .models import User_Registration_Table

class AccessTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="member@example.org", password="Strong-test-pass-942!")
        self.profile = User_Registration_Table.objects.create(user=self.user, github_url="https://github.com/example")

    def test_default_pending(self):
        self.assertEqual(self.profile.active_status, "pending")

    def test_pending_cannot_access_dashboard(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("dashboard:participant")).status_code, 403)

    def test_approved_can_access_dashboard_and_logout(self):
        self.profile.active_status = "approved"
        self.profile.save()
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("dashboard:participant")).status_code, 200)
        self.assertEqual(self.client.get(reverse("users:logout")).status_code, 405)
        self.client.post(reverse("users:logout"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_revocation_blocks_existing_session(self):
        self.profile.active_status = "approved"
        self.profile.save()
        self.client.force_login(self.user)
        self.profile.active_status = "suspended"
        self.profile.save()
        self.assertEqual(self.client.get(reverse("learning:content_list")).status_code, 403)

    def test_missing_profile_login_does_not_crash(self):
        User.objects.create_user(username="other@example.org", password="Strong-test-pass-942!")
        response = self.client.post(reverse("users:login"), {"email": "other@example.org", "password": "Strong-test-pass-942!"})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_invalid_registration_does_not_crash(self):
        response = self.client.post(reverse("users:register"), {"email": "not-an-email"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.count(), 1)

    def test_nonstaff_cannot_access_admin_dashboard(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("dashboard:admin_dashboard")).status_code, 403)

    def test_anonymous_redirect(self):
        self.assertEqual(self.client.get(reverse("dashboard:participant")).status_code, 302)

    def test_csrf_required_for_logout(self):
        from django.test import Client
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post(reverse("users:logout")).status_code, 403)
