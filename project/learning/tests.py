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


from .catalog import load_catalog, resource_catalog, valid_path


class ResourceLibraryTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="frontend-learner")
        self.profile = User_Registration_Table.objects.create(user=self.user, active_status="approved", study_path="FRT_DEV")
        self.url = reverse("learning:content_list")
        self.client.force_login(self.user)

    def test_frontend_catalog_uses_actual_department_resources(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Learning resource library")
        self.assertContains(response, "HTML Foundations")
        self.assertNotContains(response, "Advanced Machine Learning")
        self.assertContains(response, "Beacon-Innovation-Hub/LEARNING-RESOURCES/blob/")

    def test_filter_and_shared_foundations(self):
        response = self.client.get(self.url, {"q": "JavaScript Foundations"})
        self.assertContains(response, "JavaScript Foundations")
        self.assertNotContains(response, "HTML Foundations")
        response = self.client.get(self.url, {"scope": "shared"})
        self.assertContains(response, "Fields in Computer Sciences")

    def test_pending_member_cannot_read_library(self):
        self.profile.active_status = "pending"
        self.profile.save(update_fields=["active_status"])
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_post_is_not_allowed(self):
        self.assertEqual(self.client.post(self.url).status_code, 405)

    def test_empty_cloud_placeholder_is_not_openable(self):
        self.profile.study_path = "CLOUD"
        self.profile.save(update_fields=["study_path"])
        response = self.client.get(self.url)
        self.assertContains(response, "In development")
        self.assertNotContains(response, "/blob/" + load_catalog()[0] + "/CLOUD")

    def test_fullstack_has_both_tracks_and_data_engineer_is_scoped(self):
        fullstack = resource_catalog("FS_DEV")
        paths = [item["path"] for group in fullstack["groups"] for item in group["items"]]
        self.assertTrue(any("/FRONTEND/" in path for path in paths))
        self.assertTrue(any("/BACKEND/" in path for path in paths))
        engineer = resource_catalog("DE")
        self.assertFalse(any("/Data Scientist/" in item["path"] for group in engineer["groups"] for item in group["items"]))

    def test_pinned_links_encode_special_characters(self):
        revision, items = load_catalog()
        csharp = next(item for item in items if "/C#/" in item["path"])
        self.assertIn(revision, csharp["url"])
        self.assertIn("C%23/", csharp["url"])
        self.assertFalse(valid_path("../secret.md"))
        self.assertFalse(valid_path("/secret.md"))
        self.assertFalse(valid_path("folder/../secret.md"))

    def test_unknown_path_and_scope_do_not_expose_other_departments(self):
        self.profile.study_path = "UNKNOWN"
        self.profile.save(update_fields=["study_path"])
        response = self.client.get(self.url, {"scope": "all"})
        self.assertContains(response, "No matching resources")
        self.assertNotContains(response, "JavaScript Foundations")
