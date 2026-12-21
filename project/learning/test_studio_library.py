from copy import deepcopy
from io import StringIO
import json
from types import SimpleNamespace
from unittest.mock import patch
from django.core.management import call_command
from django.http import Http404
from django.test import SimpleTestCase, TestCase, RequestFactory, override_settings
from django.contrib.auth import get_user_model
from django.urls import reverse, resolve
from . import studio_library as lib, studio_views as views

class StudioLibraryTests(SimpleTestCase):
    def setUp(self):
        self.request = RequestFactory().get("/learn/studio/cdf/")
        self.request.user = SimpleNamespace(is_authenticated=False, is_staff=False)

    def test_exact_catalogue_coverage(self):
        sources = lib.source_map()
        self.assertEqual(len(sources), 81)
        self.assertEqual(set(sources), {(course,key) for course,cards in lib.CARDS.items() for key in cards})
        for source in sources.values():
            episode = lib.build_episode(source)
            self.assertEqual(len(episode["turns"]), 8)
            self.assertEqual(episode["status"], "draft")
            self.assertEqual(len(episode["timing"]), 8)
            self.assertTrue(all(t["audio"] is None and not t["verified"] for t in episode["timing"]))
            self.assertTrue(episode["visual"] and episode["checkpoint"]["feedback"])

    def test_expanded_dialogues_and_scene_coverage(self):
        from .studio_models import MODELS
        sources = lib.source_map()
        self.assertEqual(set(sources), {(course,key) for course,rows in lib.EXTENSIONS.items() for key in rows})
        self.assertEqual(len(MODELS), 50)
        self.assertTrue(set(MODELS).issubset(sources))
        for identity, source in sources.items():
            episode = lib.build_episode(source)
            self.assertEqual([t["speaker"] for t in episode["turns"]], ["Learner","Facilitator"] * 4)
            self.assertEqual([t["scene"] for t in episode["turns"]], ["text","table","text","text","text","chart","practice","answer"])
            self.assertEqual(len({t["text"] for t in episode["turns"]}),8)
            self.assertEqual(episode["simulation"],MODELS.get(identity))
            self.assertEqual(episode["edition"],"1.2")
            self.assertEqual(episode["fingerprint"],lib.fingerprint(episode))
            self.assertFalse(lib.reviewed(episode,{}))
            if identity in MODELS:
                changed = deepcopy(episode)
                changed["simulation"]["title"] += " changed"
                self.assertNotEqual(lib.fingerprint(changed),episode["fingerprint"])

    def test_fingerprint_invalidates_review_on_change(self):
        episode = lib.build_episode(lib.source_map()[("ds101","scientific-workflow")])
        key = "ds101/scientific-workflow/en"
        reviews = {key: {"fingerprint": episode["fingerprint"], "academic": True, "visual": True, "accessibility": True}}
        self.assertTrue(lib.reviewed(episode,reviews))
        changed = deepcopy(episode)
        changed["turns"][1]["text"] += " Changed."
        self.assertFalse(lib.reviewed(changed,reviews))
        changed = deepcopy(episode)
        changed["source_sha256"] = "changed"
        self.assertFalse(lib.reviewed(changed,reviews))

    @patch.object(lib,"studio_enabled",return_value=True)
    @patch.object(lib,"published_lessons",return_value=[])
    @patch.object(lib,"review_manifest",return_value={})
    def test_anonymous_cannot_see_drafts(self,*_):
        self.assertEqual(lib.visible_episodes(self.request), [])

    @override_settings(BIH_LEARNING_STUDIO_EDITORIAL=True)
    @patch.object(lib,"studio_enabled",return_value=True)
    @patch.object(lib,"published_lessons",return_value=[])
    def test_editorial_staff_only(self,*_):
        self.request.user = SimpleNamespace(is_authenticated=True,is_staff=False)
        self.assertFalse(lib.editorial_access(self.request))
        self.request.user.is_staff = True
        self.assertTrue(lib.editorial_access(self.request))
        self.assertEqual(len(lib.visible_episodes(self.request)),81)
        self.assertEqual(lib.visible_episodes(self.request,locale="zu"),[])

    @patch.object(views,"studio_enabled",return_value=False)
    def test_disabled_view(self,*_):
        with self.assertRaises(Http404):
            views.library(self.request,"cdf")

    def test_offline_episode_export(self):
        out = StringIO()
        call_command("studio_inventory","--all-drafts","--episodes",stdout=out)
        data = json.loads(out.getvalue())
        self.assertEqual(len(data),81)
        self.assertTrue(all(e["status"]=="draft" and len(e["turns"])==8 for e in data))

    def test_translated_content_must_match_source(self):
        source = lib.source_map()[("ds101","scientific-workflow")]
        key = "ds101/scientific-workflow/zu"
        # Synthetic fixture verifies routing and revision validation, not translation quality.
        fixture = {"source_sha256":source.digest,"title":"Fixture",
                   "card":["Question","Explanation",["Visual"],"Prediction","Feedback"]}
        with patch.object(lib,"translations",return_value={key:fixture}):
            episode = lib.build_episode(source,"zu")
            self.assertEqual(episode["locale"],"zu")
            self.assertFalse(lib.reviewed(episode,{}))
            fixture["source_sha256"] = "stale"
            self.assertIsNone(lib.build_episode(source,"zu"))
        self.assertIsNone(lib.build_episode(source,"unknown"))

class StudioViewIntegrationTests(TestCase):
    @override_settings(BIH_LEARNING_STUDIO_EDITORIAL=True)
    @patch.object(views,"studio_enabled",return_value=True)
    @patch.object(lib,"studio_enabled",return_value=True)
    @patch.object(lib,"published_lessons",return_value=[])
    def test_editorial_view_contains_transcript_and_no_network(self,*_):
        self.request = RequestFactory().get("/learn/studio/ds101/scientific-workflow/")
        self.request.user = get_user_model().objects.create_user(username="studio-editor", is_staff=True)
        response = views.episode(self.request,"ds101","scientific-workflow")
        self.assertContains(response,"Editorial draft")
        self.assertContains(response,"Full transcript")
        self.assertContains(response,"Silent timed preview")
        self.assertIn("connect-src 'none'",response["Content-Security-Policy"])
        self.assertEqual(response["X-Robots-Tag"],"noindex, nofollow")
        self.assertEqual(resolve(reverse("public_learning:studio_episode",args=["ds101","scientific-workflow"])).func,views.episode)

