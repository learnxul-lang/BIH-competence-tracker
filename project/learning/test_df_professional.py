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
