"""Professional extension regression coverage without changing official progression."""
import re
from pathlib import Path

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .df_professional import KEYS, ROOT, sections, render_notes


class ProfessionalExtensionTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_superuser(username="df-admin")
        self.client.force_login(self.admin)

    def test_every_competency_has_both_original_and_expanded_notes(self):
        for filename in ("df_original.md", "df_visual_extension.md"):
            self.assertEqual(tuple(sections(filename)), KEYS)

    def test_all_visuals_have_runtime_definitions(self):
        source = "".join(p.read_text(encoding="utf-8") for p in ROOT.glob("*.md"))
        markers = re.findall(r"\[\[visual:([a-z0-9-]+)\]\]", source)
        self.assertEqual(len(markers), len(set(markers)))
        runtime = (Path(__file__).parent / "static/learning/df_professional.js").read_text()
        for marker in markers:
            self.assertTrue(marker == "quiz" or re.search(r'(?m)^\s*["\']?' + re.escape(marker) + r'["\']?\s*:', runtime), marker)

    def test_math_and_visual_markers_render(self):
        body = str(render_notes(sections("df_visual_extension.md")["df005"]))
        self.assertIn("<math", body)
        self.assertIn('data-df-visual="normal"', body)
        self.assertNotIn("[[visual:", body)
        self.assertNotIn("BIHDFPLACEHOLDER", body)

    def test_every_page_and_course_menu(self):
        for key in KEYS:
            response = self.client.get(reverse("learning:df_professional", args=[key]))
            self.assertContains(response, key.upper())
            self.assertContains(response, "df_professional.js")
        for url in (reverse("learning:content_list"),
                    reverse("learning:foundation_v3", args=["lab-01"]) + "?stage=learn"):
            response = self.client.get(url)
            self.assertContains(response, reverse("learning:df_professional", args=["df010"]))
        self.assertEqual(self.client.get(reverse("learning:df_professional", args=["df011"])).status_code, 404)

    def test_notes_never_write_official_results(self):
        from .models import FoundationUnitProgress, FoundationPracticeAttempt, LessonSubmission
        models = (FoundationUnitProgress, FoundationPracticeAttempt, LessonSubmission)
        before = [m.objects.count() for m in models]
        url = reverse("learning:df_professional", args=["df005"])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.post(url, {"action": "submit"}).status_code, 405)
        self.assertEqual(before, [m.objects.count() for m in models])

    def test_anonymous_cannot_open_protected_preview(self):
        self.client.logout()
        self.assertNotEqual(self.client.get(reverse("learning:df_professional", args=["df010"])).status_code, 200)


class UnifiedCourseContentsTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_superuser(username="unified-admin")
        self.client.force_login(self.admin)

    def test_outline_placement_preserves_official_units_and_counts(self):
        from .course_contents import course_contents
        from .roadmap import foundation_modules
        from .foundation_v3 import snapshot
        official = foundation_modules(self.admin, True)
        outline = course_contents(official, [])
        self.assertEqual([m["number"] for m in outline],
                         [f"{n:02}" for n in range(12)] + ["capstone"])
        expected = {4: ["df004"], 6: ["df002", "df003"], 7: ["df001"],
                    8: ["df005"], 9: ["df006", "df008"],
                    10: ["df007", "df009"], 11: ["df010"]}
        for n, module in enumerate(outline[:-1]):
            self.assertEqual([r["key"] for r in module["units"] if r.get("teaching")],
                             expected.get(n, []))
        old = [r for m in official for r in m["units"]]
        new = [r for m in outline for r in m["units"] if not r.get("teaching")]
        self.assertEqual(old, new)
        self.assertEqual([r["key"] for r in new], [r["key"] for r in snapshot(self.admin)])
        self.assertEqual(sum(m["total"] for m in outline), 41)

    def test_same_outline_on_all_course_surfaces(self):
        urls = [reverse("learning:content_list"),
                reverse("learning:foundation_v3", args=["lab-01"]) + "?stage=learn"]
        urls += [reverse("learning:df_professional", args=[key]) for key in KEYS]
        expected = [f"{n:02}" for n in range(12)] + ["capstone"]
        for url in urls:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, url)
            self.assertEqual(re.findall(r'data-course-module="([^"]+)"',
                                       response.content.decode()), expected, url)
            self.assertNotContains(response, "Professional Data Competency Extension")
            self.assertContains(response, reverse("learning:df_professional", args=["df010"]))

    def test_locked_assessment_is_not_unlocked_by_teaching_links(self):
        from .course_contents import course_contents, adjacent_lessons
        from .roadmap import foundation_modules
        official = foundation_modules(self.admin, True)
        for module in official:
            for unit in module["units"]:
                if unit["key"] == "capstone":
                    unit["url"] = None
                    unit["status"] = "Locked"
        outline = course_contents(official, [])
        self.assertIsNone(outline[-1]["units"][0]["url"])
        self.assertEqual(outline[-1]["units"][0]["status"], "Locked")
        _, following = adjacent_lessons(outline, "df010")
        self.assertEqual(following["key"], "capstone")
        self.assertIsNone(following["url"])
