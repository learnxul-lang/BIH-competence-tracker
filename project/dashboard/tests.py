from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from users.models import RoleGrant

class DashboardTests(TestCase):
    def test_staff_flag_alone_does_not_grant_bih_access(self):
        staff = User.objects.create_user(username="staff", is_staff=True)
        self.client.force_login(staff)
        self.assertEqual(self.client.get(reverse("dashboard:admin_dashboard")).status_code, 403)
        RoleGrant.objects.create(user=staff, role="administrator")
        self.assertEqual(self.client.get(reverse("dashboard:admin_dashboard")).status_code, 200)

    def test_django_admin_login_redirects_to_bih(self):
        self.assertRedirects(self.client.get(reverse("admin:login")), reverse("users:login"), fetch_redirect_response=False)
