from django.test import SimpleTestCase
from .studio_pipeline import Source, inventory, draft, validate_episode, mock_manifest

class StudioPipelineTests(SimpleTestCase):
    def setUp(self):
        self.source = Source("cdf", "example", "Counts", "Count whole items.")
        self.episode = draft(self.source)

    def test_inventory(self):
        rows = inventory([{"id":"a","title":"A","markdown":"Notes"}],
                         [[{"key":"b","title":"B","chunks":[{"markdown":"Code"}]}]])
        self.assertEqual([(r.course,r.key) for r in rows],[("cdf","a"),("ds101","b")])

    def test_source_change_blocks_episode(self):
        with self.assertRaises(ValueError):
            validate_episode(self.episode, Source("cdf","example","Counts","Changed"))

    def test_draft_cannot_publish(self):
        with self.assertRaises(ValueError):
            validate_episode(self.episode,self.source,publish=True)

    def test_mock_no_audio(self):
        self.episode["turns"] = [{"speaker":"Learner","scene":"count","text":"Count five apples."}]
        self.assertTrue(validate_episode(self.episode,self.source))
        result = mock_manifest(self.episode)[0]
        self.assertIsNone(result["audio"])
        self.assertFalse(result["verified"])

    def test_unknown_scene_rejected(self):
        self.episode["turns"] = [{"speaker":"Learner","scene":"external","text":"Example"}]
        with self.assertRaises(ValueError):
            validate_episode(self.episode,self.source)

    def test_real_curriculum_inventory(self):
        from .public_learning import catalogue
        from .ds101 import lessons
        rows = catalogue()["lessons"]
        modules = [lessons(i) for i in range(1,7)]
        sources = inventory(rows, modules)
        self.assertEqual(len(rows), 43)
        self.assertEqual(len(sources), 43 + sum(map(len, modules)))
        self.assertTrue(all(validate_episode(draft(s), s) for s in sources))
        self.assertTrue(all(draft(s)["status"] == "draft" for s in sources))

    def test_offline_inventory_command(self):
        import json
        from io import StringIO
        from django.core.management import call_command
        output = StringIO()
        call_command("studio_inventory", "--all-drafts", stdout=output)
        episodes = json.loads(output.getvalue())
        self.assertEqual(sum(e["course"] == "cdf" for e in episodes), 43)
        self.assertTrue(all(e["status"] == "draft" and not e["turns"] for e in episodes))
