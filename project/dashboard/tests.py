from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

class DashboardTests(TestCase):
    def test_staff_dashboard_redirects_to_django_admin(self):
        staff = User.objects.create_user(username="staff", is_staff=True)
        self.client.force_login(staff)
        self.assertRedirects(self.client.get(reverse("dashboard:admin_dashboard")), reverse("admin:index"), fetch_redirect_response=False)
