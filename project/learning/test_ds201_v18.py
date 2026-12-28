"""Regression gates for the academic revision; public practice never grants competence."""
from pathlib import Path
from urllib.parse import urlsplit

from django.test import SimpleTestCase, override_settings
from django.urls import reverse

from .ds201 import DOCUMENTS, TEACHING_VERSION, curriculum

HOST = "learn.beaconinnovationhub.co.za"
ACADEMIC_REFERENCE_HOSTS = {
    "openstax.org", "assets.openstax.org", "www.amstat.org", "www.nist.gov",
    "itl.nist.gov", "www.itl.nist.gov", "online.stat.psu.edu", "scikit-learn.org",
    "pandas.pydata.org", "docs.scipy.org",
}


@override_settings(ALLOWED_HOSTS=[HOST, "testserver"], BIH_PUBLIC_LEARNING_ENABLED=True)
class DS201AcademicRevisionTests(SimpleTestCase):
    def test_complete_revision_and_source_parity(self):
        self.assertEqual(TEACHING_VERSION, "1.8")
        root = Path(__file__).resolve().parents[2]
        lessons, checks, labs, keys = 0, 0, 0, set()
        for number, path in DOCUMENTS.items():
            data = curriculum(number)
            doc = (root / path).read_text(encoding="utf-8")
            self.assertEqual(data["academic_revision"], TEACHING_VERSION)
            self.assertGreaterEqual(len(data["references"]), 2)
            for reference in data["references"]:
                self.assertTrue(reference["title"])
                url = urlsplit(reference["url"])
                self.assertEqual(url.scheme, "https")
                self.assertIn(url.netloc, ACADEMIC_REFERENCE_HOSTS)
                self.assertIn(reference["url"], doc)
            for row in data["lessons"]:
                with self.subTest(lesson=row["key"]):
                    self.assertNotIn(row["key"], keys)
                    keys.add(row["key"])
                    self.assertGreaterEqual(len(row["markdown"].split()), 200)
                    self.assertIn(row["markdown"], doc)
                    self.assertIn(row["academic_practice"]["question"], doc)
                    self.assertIn(row["academic_practice"]["solution"], doc)
                    self.assertGreater(len(row["academic_practice"]["question"].split()), 10)
                    self.assertGreater(len(row["academic_practice"]["solution"].split()), 15)
            lessons += len(data["lessons"])
            checks += len(data["questions"])
            labs += len(data["labs"])
        self.assertEqual((lessons, checks, labs), (62, 72, 61))

    def test_every_lesson_has_readonly_practice_and_references(self):
        home = self.client.get(reverse("public_learning:ds201_home"), HTTP_HOST=HOST)
        self.assertContains(home, "V1.8 public teaching release")
        lab_url = reverse("public_learning:ds201_lab_index")
        self.assertNotContains(home, f'href="{lab_url}"')
        for number in DOCUMENTS:
            data = curriculum(number)
            for row in data["lessons"]:
                with self.subTest(lesson=row["key"]):
                    response = self.client.get(reverse("public_learning:ds201_lesson", args=[row["key"]]), HTTP_HOST=HOST)
                    self.assertContains(response, 'id="ds201-academic-practice"')
                    self.assertContains(response, "<details><summary>Show worked explanation</summary>")
                    self.assertContains(response, "This is ungraded and does not grant competence.")
                    self.assertContains(response, 'id="ds201-academic-references-heading"')
                    self.assertContains(response, data["references"][0]["url"])
                    self.assertNotContains(response, f'href="{lab_url}"')
                    self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")
                    self.assertIn("no-store", response["Cache-Control"])
