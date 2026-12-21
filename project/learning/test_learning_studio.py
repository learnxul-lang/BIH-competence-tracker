from unittest.mock import patch
from django.test import SimpleTestCase, RequestFactory
from django.urls import reverse, resolve
from django.http import Http404
from django.contrib.auth.models import AnonymousUser
from . import learning_studio as studio

class LearningStudioTests(SimpleTestCase):
    def setUp(self):
        self.request = RequestFactory().get("/learn/studio/discrete-continuous-data/")
        self.request.user = AnonymousUser()

    def test_route(self):
        self.assertEqual(resolve(reverse("public_learning:studio_pilot")).func, studio.pilot)

    @patch.dict("os.environ", {"BIH_LEARNING_STUDIO_ENABLED": "false"})
    def test_disabled_by_default(self):
        self.assertFalse(studio.available(self.request))
        with self.assertRaises(Http404):
            studio.pilot(self.request)

    @patch.dict("os.environ", {"BIH_LEARNING_STUDIO_ENABLED": "true"})
    @patch.object(studio, "enabled", return_value=True)
    @patch.object(studio, "is_learning_host", return_value=True)
    @patch.object(studio, "published_lessons", return_value=[{"id": studio.SOURCE_ID}])
    def test_approved_pilot(self, *_):
        response = studio.pilot(self.request)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Discrete and continuous data")
        self.assertContains(response, "Number of patients", count=None)
        self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")
        self.assertIn("media-src 'self'", response["Content-Security-Policy"])

    @patch.dict("os.environ", {"BIH_LEARNING_STUDIO_ENABLED": "true"})
    @patch.object(studio, "enabled", return_value=True)
    @patch.object(studio, "is_learning_host", return_value=False)
    def test_other_host_blocked(self, *_):
        self.assertFalse(studio.available(self.request))

    @patch.dict("os.environ", {"BIH_LEARNING_STUDIO_ENABLED": "true"})
    @patch.object(studio, "enabled", return_value=True)
    @patch.object(studio, "is_learning_host", return_value=True)
    @patch.object(studio, "published_lessons", return_value=[])
    def test_unpublished_source_blocked(self, *_):
        self.assertFalse(studio.available(self.request))

    def test_script_has_valid_scenes_and_two_hosts(self):
        self.assertEqual({t[0] for t in studio.TURNS}, {"Learner", "Facilitator"})
        self.assertTrue(all(t[2] and t[1] in {"shop","count","measure","compare","practice","answer"} for t in studio.TURNS))
        self.assertEqual(studio.TURNS[-2][1], "practice")
        self.assertEqual(studio.TURNS[-1][1], "answer")
