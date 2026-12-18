import csv
import json
import xml.etree.ElementTree as ET
from pathlib import Path

from django.test import SimpleTestCase, override_settings
from django.urls import reverse

from .data_format_addendum import TOPICS, insert_addendum
from .foundation_expanded import expanded_notes
from .public_learning import catalogue
from .v22_source import source_manifest, SOURCE_SHA256, PUBLIC_SHA256

DATA = Path(__file__).parent / "static/public_learning/data_formats"


@override_settings(BIH_PUBLIC_LEARNING_ENABLED=True, BIH_PUBLIC_LEARNING_PREVIEW=True,
                   BIH_V4_ANALYTICS_ENABLED=False, ENVIRONMENT="test")
class FormatAddendumTests(SimpleTestCase):
    def page(self, lesson_id):
        row = next(r for r in catalogue()["lessons"] if r["id"] == lesson_id)
        return self.client.get(reverse("public_learning:lesson", args=[row["module"], row["slug"]]), follow=True)

    def test_module_zero_conceptual_and_diagram_placement(self):
        response = self.page("v4-00-structure-sources-and-observations")
        self.assertContains(response, 'data-format-lesson="module00"')
        for marker in ("data-format-csv", "data-format-tree", "data-format-converter"):
            self.assertContains(response, marker)
        for diagram in ("json-pair", "xml-element", "xml-tree", "pipeline"):
            self.assertContains(response, 'data-format-diagram="' + diagram + '"', count=1)
        body = response.content.decode()
        self.assertLess(body.index("Structured data follows"), body.index('data-format-lesson="module00"'))
        self.assertLess(body.index('data-format-lesson="module00"'), body.index("Sources include"))
        for code in ("pd.read_csv(", "json.load(", "ET.parse(", "np.loadtxt(", "plt.bar("):
            self.assertNotContains(response, code)
        self.assertNotContains(response, "Reveal explanation")
        self.assertNotContains(response, "python_studio.js")
        self.assertContains(response, "data_formats.js")

    def test_reading_examples_in_relevant_modules(self):
        for lesson_id, topic in TOPICS.items():
            if topic == "module00":
                continue
            with self.subTest(topic=topic):
                response = self.page(lesson_id)
                self.assertContains(response, 'data-format-lesson="' + topic + '"', count=1)
                self.assertNotContains(response, 'data-format-lesson="module00"')
                self.assertNotContains(response, "python_studio.js")
        self.assertContains(self.page("v4-01-functions-modules-and-classes"), "json.load(file)")
        self.assertContains(self.page("v4-01-functions-modules-and-classes"), 'ET.parse("sensor.xml")')
        self.assertContains(self.page("v4-02-arrays-and-vectorisation"), "np.loadtxt(")
        self.assertContains(self.page("v4-03-loading-and-inspecting-data"), "pd.read_xml(")
        self.assertContains(self.page("v4-06-bar-and-line-charts"), "plt.bar(")
        self.assertContains(self.page("v4-07-exploratory-data-analysis"), "Distinct IDs:")

    def test_protected_learn_mapping(self):
        for unit, topic in (("lab-01","module00"),("lab-07","python"),("lab-09","numpy"),
                            ("lab-15","pandas"),("lab-26","matplotlib"),("lab-29","eda")):
            notes = expanded_notes(unit)
            self.assertTrue(any('data-format-lesson="' + topic + '"' in n["body"] for n in notes), unit)

    def test_publication_boundary_and_pins_unchanged(self):
        self.assertEqual(len(catalogue()["lessons"]), 43)
        self.assertEqual(catalogue()["blob_sha"], "b59f69ab1a44b1fd201a3302acbeb77f1490c4bc")
        self.assertEqual(source_manifest()["source_sha256"], SOURCE_SHA256)
        self.assertEqual(PUBLIC_SHA256, "e3b7704fbb11b800c1142e847a020e518635bd52d7093b64ec8102c16c2fd8ca")
        with override_settings(ENVIRONMENT="production", BIH_PUBLIC_LEARNING_PREVIEW=False,
                               BIH_PUBLIC_LEARNING_APPROVED_LESSONS="", BIH_PUBLIC_LEARNING_APPROVED_REVISION=""):
            self.assertEqual(self.page("v4-00-structure-sources-and-observations").status_code, 404)
        self.assertEqual(self.client.get(reverse("v4learning:practice")).status_code, 302)

    def test_fallback_and_unrelated_lesson(self):
        body = "<p>Structured data.</p><p>Sources include surveys.</p>"
        result = insert_addendum("v4-00-structure-sources-and-observations", body)
        self.assertLess(result.index("data-format-csv"), result.index("Sources include"))
        self.assertEqual(insert_addendum("unrelated", body), body)

    def test_downloaded_samples_are_equivalent(self):
        with (DATA / "participants.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        for row in rows:
            for field in ("id", "projects_completed"):
                row[field] = int(row[field])
        with (DATA / "participants.json").open(encoding="utf-8") as f:
            self.assertEqual(rows, json.load(f))
        xml_rows = [{child.tag: int(child.text) if child.tag in ("id", "projects_completed") else child.text
                     for child in node} for node in ET.parse(DATA / "participants.xml").getroot()]
        self.assertEqual(rows, xml_rows)
        self.assertEqual(sum(row["projects_completed"] for row in rows), 10)
        self.assertEqual(len({row["id"] for row in rows}), 3)
        with (DATA / "participant.json").open(encoding="utf-8") as f:
            self.assertEqual(json.load(f)["skills"], ["Python", "SQL", "Pandas"])
        root = ET.parse(DATA / "sensor.xml").getroot()
        self.assertEqual(root.find("measurement").text, "85.6")
        self.assertEqual(root.find("measurement").get("unit"), "Celsius")
