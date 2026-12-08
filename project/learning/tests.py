from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from users.models import User_Registration_Table

class LearningTests(TestCase):
    def test_unimplemented_endpoint_returns_explicit_status(self):
        user = User.objects.create_user(username="learner")
        User_Registration_Table.objects.create(user=user, active_status="approved")
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse("learning:task_list")).status_code, 501)
        self.assertEqual(self.client.get(reverse("learning:update_progress")).status_code, 405)
        self.assertEqual(self.client.post(reverse("learning:set_lab_estimate")).status_code, 403)
