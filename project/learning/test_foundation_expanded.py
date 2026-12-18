from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from learning.foundation_v3 import units, VERSION
from learning.foundation_expanded import UNIT_LESSONS, expanded_notes
from learning.public_learning import catalogue
from learning.models import FoundationUnitProgress, FoundationPracticeAttempt, LessonSubmission, SubmissionGrade
from users.models import User_Registration_Table

@override_settings(BIH_PUBLIC_LEARNING_ENABLED=True, BIH_PUBLIC_LEARNING_PREVIEW=True, ENVIRONMENT="test")
class ExpandedFoundationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="expanded-learner")
        User_Registration_Table.objects.create(user=self.user, active_status="approved", study_path="DS")
        self.client.force_login(self.user)
        self.url = reverse("learning:foundation_v3", args=["lab-01"])

    def test_all_official_labs_and_all_43_lessons_mapped(self):
        self.assertEqual(set(UNIT_LESSONS), {u["key"] for u in units() if u["kind"] == "lab"})
        self.assertEqual({i for ids in UNIT_LESSONS.values() for i in ids}, {r["id"] for r in catalogue()["lessons"]})
        for key in UNIT_LESSONS:
            self.assertEqual([n["id"] for n in expanded_notes(key) if n["id"] in UNIT_LESSONS[key]], UNIT_LESSONS[key])

    def test_source_manifest_fidelity_and_access(self):
        from learning.v22_source import source_manifest, source_section, decode_private
        manifest = source_manifest()
        self.assertEqual(set(manifest["lesson_ids"]), {r["id"] for r in catalogue()["lessons"]})
        self.assertEqual(manifest["counts"]["demos"], 60)
        self.assertEqual(manifest["counts"]["worked_examples"], 138)
        self.assertEqual(manifest["counts"]["practice_items"], 231)
        public = "".join(source_section(k) for k in manifest["parts"])
        self.assertEqual(public.count("data-v22-demo="), 54)
        self.assertNotIn("Practise independently:", public)
        self.assertNotIn("Reveal explanation", public)
        self.assertFalse(source_section("source-lab-01"))
        self.assertIsNone(decode_private("not-a-pack"))
        runtime = reverse("learning:v22_source_runtime", args=["lab-13"])
        self.assertEqual(self.client.get(runtime).status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get(runtime).status_code, 302)

    def test_learn_replaced_in_place_no_progress_changes(self):
        response = self.client.get(self.url, {"stage": "learn"})
        self.assertContains(response, 'data-v4-lesson="v4-01-variables-and-types"')
        self.assertContains(response, "Variables, type choices and conversion in detail")
        self.assertContains(response, 'data-v4-demo="stock"')
        self.assertContains(response, "public_learning/v22_source.js")
        self.assertNotContains(response, "What you will learn")
        self.assertContains(response, 'value="learn"')
        self.assertEqual(FoundationUnitProgress.objects.count(), 0)
        self.assertEqual(FoundationPracticeAttempt.objects.count(), 0)
        self.assertEqual(LessonSubmission.objects.count(), 0)
        self.assertEqual(SubmissionGrade.objects.count(), 0)
        self.assertEqual(self.client.post(self.url, {"version": VERSION, "action": "learn"}).status_code, 302)
        self.assertTrue(FoundationUnitProgress.objects.get(user=self.user, unit="lab-01").learned)
        self.assertNotContains(self.client.get(self.url, {"stage": "demo"}), 'data-v4-lesson=')
        self.assertEqual(self.client.get(reverse("learning:foundation_v3", args=["lab-02"])).status_code, 403)

    @override_settings(BIH_PUBLIC_LEARNING_PREVIEW=False, ENVIRONMENT="production", BIH_PUBLIC_LEARNING_APPROVED_REVISION="", BIH_PUBLIC_LEARNING_APPROVED_LESSONS="")
    def test_unapproved_content_not_embedded(self):
        self.assertEqual(expanded_notes("lab-01"), [])

    @override_settings(BIH_PUBLIC_LEARNING_ENABLED=False)
    def test_flag_off_preserves_legacy_fallback(self):
        response = self.client.get(self.url, {"stage": "learn"})
        self.assertContains(response, "What you will learn")
        self.assertNotContains(response, "data-v4-lesson=")


    def test_lab01_shows_only_corresponding_variables_topic(self):
        from learning.foundation_expanded import PREPARATORY_KEYS, VARIABLES_KEY
        response = self.client.get(self.url, {"stage": "learn"})
        self.assertContains(response, '<h2>Variables and data types</h2>', html=True)
        self.assertContains(response, 'data-v4-lesson="' + VARIABLES_KEY + '"')
        for topic in PREPARATORY_KEYS:
            self.assertNotContains(response, 'data-v4-lesson="' + topic + '"')
        self.assertContains(response, 'value="learn"')
        self.assertEqual(FoundationUnitProgress.objects.count(), 0)

    def test_preparatory_topics_are_individually_addressable_and_read_only(self):
        from learning.foundation_expanded import PREPARATORY_KEYS, module_zero_links, setup_links
        links = module_zero_links() + setup_links()
        self.assertEqual({row["key"] for row in links}, set(PREPARATORY_KEYS))
        for link in links:
            with self.subTest(topic=link["key"]):
                response = self.client.get(link["url"])
                self.assertContains(response, '<h2>' + link["title"] + '</h2>', html=True)
                self.assertContains(response, 'data-v4-lesson="' + link["key"] + '"')
                for other in PREPARATORY_KEYS:
                    if other != link["key"]:
                        self.assertNotContains(response, 'data-v4-lesson="' + other + '"')
                self.assertNotContains(response, 'value="learn"')
                self.assertEqual(self.client.post(link["url"], {"version": VERSION, "action": "learn"}).status_code, 405)
        self.assertEqual(FoundationUnitProgress.objects.count(), 0)
        self.assertEqual(FoundationPracticeAttempt.objects.count(), 0)
        self.assertEqual(LessonSubmission.objects.count(), 0)
        self.assertEqual(self.client.get(reverse("learning:foundation_topic", args=["v4-01-variables-and-types"])).status_code, 404)
        self.assertEqual(self.client.get(reverse("learning:foundation_v3", args=["lab-02"])).status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get(links[0]["url"]).status_code, 302)

    def test_preparatory_links_appear_in_correct_modules(self):
        from learning.foundation_expanded import INTRO_KEYS, SETUP_KEY
        response = self.client.get(self.url, {"stage": "learn"})
        modules = {m["number"]: m for m in response.context["unified_course_contents"]}
        self.assertEqual([r["key"] for r in modules["00"]["units"]],
                         ["source-overview", *INTRO_KEYS])
        self.assertEqual([r["key"] for r in modules["01"]["units"]][:2],
                         [SETUP_KEY, "lab-01"])
        self.assertEqual(modules["01"]["total"], 9)

    @override_settings(BIH_PUBLIC_LEARNING_ENABLED=False)
    def test_preparatory_pages_respect_disabled_content(self):
        self.assertEqual(self.client.get(reverse("learning:foundation_topic", args=["v4-00-data-and-information"])).status_code, 404)


    def test_project_preparation_relocated_without_unlocking_assessment(self):
        from learning.foundation_expanded import PROJECT_KEY, PROJECT_TOPICS, assessed_notes
        url = reverse("learning:foundation_topic", args=[PROJECT_KEY])
        self.assertEqual(self.client.get(url).status_code, 403)
        response = self.client.get(self.url, {"stage": "learn"})
        module = next(m for m in response.context["unified_course_contents"] if m["number"] == "11")
        project = next(r for r in module["units"] if r["key"] == PROJECT_KEY)
        self.assertIsNone(project["url"])
        self.assertFalse(any(n["id"] in PROJECT_TOPICS for n in assessed_notes("lab-34")))
        admin = get_user_model().objects.create_superuser(username="project-correspondence-admin")
        self.client.force_login(admin)
        response = self.client.get(url)
        self.assertContains(response, "<h2>Integrated data investigation</h2>", html=True)
        self.assertContains(response, 'data-v4-lesson="' + PROJECT_KEY + '"')
        self.assertNotContains(response, 'value="learn"')
        self.assertEqual(FoundationUnitProgress.objects.count(), 0)
        documentation = self.client.get(reverse("learning:foundation_v3", args=["lab-34"]), {"stage": "learn"})
        self.assertNotContains(documentation, 'data-v4-lesson="' + PROJECT_KEY + '"')
        self.assertContains(documentation, 'data-v4-lesson="focus-lab-34"')
        self.assertNotContains(documentation, 'data-v4-lesson="v4-08-validation-and-documentation"')


    def test_learner_facing_course_labels_are_version_neutral(self):
        from learning.v22_source import source_manifest, source_section
        response = self.client.get(self.url, {"stage": "learn"})
        self.assertContains(response, "<h4>Learning notes</h4>", html=True)
        self.assertNotContains(response, "V2.2")
        guide = self.client.get(reverse("learning:foundation_topic", args=["source-overview"]))
        self.assertContains(guide, "Common Data Foundations")
        self.assertNotContains(guide, "V2.2")
        self.assertNotIn("V2.2", source_section("source-overview"))
        self.assertIn("V2.2", source_manifest()["parts"]["source-overview"][0]["html"])
        self.assertNotContains(self.client.get(reverse("learning:content_list")), "V2.2")


    def test_primary_source_topics_are_presented_once(self):
        from collections import Counter
        from learning.foundation_expanded import assessed_notes, PRIMARY_TOPIC_OWNER, PREPARATORY_KEYS, PROJECT_TOPICS
        from learning.foundation_progression import FOCUS
        originals = {r["id"] for r in catalogue()["lessons"]}
        counts = Counter(note["id"] for unit_key in UNIT_LESSONS
                         for note in assessed_notes(unit_key) if note["id"] in originals)
        expected = originals - set(PREPARATORY_KEYS) - set(PROJECT_TOPICS)
        self.assertEqual(set(counts), expected)
        self.assertTrue(all(n == 1 for n in counts.values()))
        self.assertEqual(set(PRIMARY_TOPIC_OWNER), originals)
        for key in FOCUS:
            self.assertIn("focus-" + key, [n["id"] for n in assessed_notes(key)])

    def test_integrated_activities_build_on_earlier_content(self):
        admin = get_user_model().objects.create_superuser(username="progression-admin")
        self.client.force_login(admin)
        for key, repeated in {
            "lab-08": ("v4-01-conditions-and-logical-operators", "v4-01-loops-and-comprehensions",
                       "v4-01-functions-modules-and-classes", "v4-01-exceptions-and-validation"),
            "lab-13": ("v4-02-dimensions-and-properties", "v4-02-aggregation-and-statistics"),
            "lab-25": ("v4-04-data-cleaning", "v4-04-missing-values", "v4-04-duplicates-and-inconsistent-categories",
                       "v4-04-types-dates-and-valid-ranges"),
            "lab-34": ("v4-08-validation-and-documentation", "v4-08-reproducibility"),
        }.items():
            response = self.client.get(reverse("learning:foundation_v3", args=[key]), {"stage": "learn"})
            self.assertContains(response, 'data-v4-lesson="focus-' + key + '"')
            self.assertContains(response, "Review earlier concepts if needed")
            for topic in repeated:
                self.assertNotContains(response, 'data-v4-lesson="' + topic + '"')
        self.assertEqual(FoundationUnitProgress.objects.count(), 0)
        self.assertEqual(LessonSubmission.objects.count(), 0)
        self.assertEqual(SubmissionGrade.objects.count(), 0)

    def test_collections_source_split_keeps_dictionary_reference_optional(self):
        from learning.foundation_expanded import assessed_notes
        collections = next(n for n in assessed_notes("lab-05") if n["id"] == "v4-01-collections")
        self.assertNotIn("Dictionaries: keys, values and nested records</h5>", collections["body"])
        reference = next(n for n in assessed_notes("lab-06") if n["id"] == "dictionary-source-reference")
        self.assertTrue(reference["reference_only"])
        self.assertIn("Dictionaries: keys, values and nested records</h5>", reference["body"])
        self.assertNotIn("Lists: positions, slices and changes</h5>", reference["body"])
