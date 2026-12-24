from pathlib import Path
from django.test import SimpleTestCase, override_settings
from django.urls import reverse

from .ds201 import curriculum

HOST = "learn.beaconinnovationhub.co.za"


@override_settings(ALLOWED_HOSTS=[HOST, "testserver"], BIH_PUBLIC_LEARNING_ENABLED=True)
class DS201PublicTests(SimpleTestCase):
    def test_curriculum_and_public_preview(self):
        data = curriculum()
        self.assertEqual(len(data["lessons"]), 7)
        self.assertEqual(len(data["questions"]), 5)
        self.assertEqual(len(data["labs"]), 6)
        self.assertEqual(len(set(row["key"] for row in data["lessons"])), 7)
        home = self.client.get(reverse("public_learning:ds201_home"), HTTP_HOST=HOST)
        self.assertContains(home, "DS201")
        self.assertContains(home, "Planned practical laboratories")
        self.assertContains(home, "not active assessments")
        for row in data["lessons"]:
            response = self.client.get(reverse("public_learning:ds201_lesson", args=[row["key"]]), HTTP_HOST=HOST)
            self.assertContains(response, row["title"])
            self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")
            self.assertIn("no-store", response["Cache-Control"])
        sampling = self.client.get(reverse("public_learning:ds201_lesson", args=["population-and-sample"]), HTTP_HOST=HOST)
        self.assertContains(sampling, "data-sampling")
        self.assertContains(sampling, "66.25%")
        stats = self.client.get(reverse("public_learning:ds201_lesson", args=["introduction-to-statistics"]), HTTP_HOST=HOST)
        self.assertContains(stats, "<math ")

    def test_boundaries(self):
        url = reverse("public_learning:ds201_home")
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url, HTTP_HOST=HOST).status_code, 405)
        self.assertEqual(self.client.get(reverse("public_learning:ds201_lesson", args=["unknown"]), HTTP_HOST=HOST).status_code, 404)
        with self.settings(BIH_PUBLIC_LEARNING_ENABLED=False):
            self.assertEqual(self.client.get(url, HTTP_HOST=HOST).status_code, 404)

    def test_document_has_same_teaching_content(self):
        source = Path(__file__).resolve().parents[2] / "docs/ds201/DS201_V1.0_Module_00.md"
        text = source.read_text(encoding="utf-8")
        for row in curriculum()["lessons"]:
            self.assertIn(row["markdown"], text)

    def test_module01_and_cross_module_navigation(self):
        data=curriculum(1)
        self.assertEqual(len(data["lessons"]),7)
        self.assertEqual(len(data["questions"]),7)
        self.assertEqual(len(data["labs"]),7)
        self.assertEqual(len(set(row["key"] for row in curriculum()["lessons"]+data["lessons"])),14)
        home=self.client.get(reverse("public_learning:ds201_home"), HTTP_HOST=HOST)
        self.assertContains(home, data["module"])
        self.assertContains(home, 'id="practice-01"')
        self.assertContains(home, 'name="practice-01-1"')
        for row in data["lessons"]:
            response=self.client.get(reverse("public_learning:ds201_lesson",args=[row["key"]]), HTTP_HOST=HOST)
            self.assertContains(response,row["title"])
            self.assertEqual(response["X-Robots-Tag"],"noindex, nofollow")
            self.assertIn("no-store",response["Cache-Control"])
        dispersion=self.client.get(reverse("public_learning:ds201_lesson",args=["dispersion"]), HTTP_HOST=HOST)
        self.assertContains(dispersion,"data-ds201-extreme")
        self.assertContains(dispersion,"3.66 h")
        self.assertContains(dispersion,"<math ")
        standard=self.client.get(reverse("public_learning:ds201_lesson",args=["standardisation"]), HTTP_HOST=HOST)
        self.assertContains(standard,"data-ds201-z")
        self.assertContains(standard,"2.18")
        last=self.client.get(reverse("public_learning:ds201_lesson",args=["bias-and-integrity"]), HTTP_HOST=HOST)
        self.assertContains(last, reverse("public_learning:ds201_lesson",args=["frequency-distributions"]))

    def test_module01_document_parity(self):
        source=Path(__file__).resolve().parents[2]/"docs/ds201/DS201_V1.1_Module_01.md"
        text=source.read_text(encoding="utf-8")
        for row in curriculum(1)["lessons"]:
            self.assertIn(row["markdown"],text)
