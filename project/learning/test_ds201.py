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

    def test_module02_classroom_and_cross_module_navigation(self):
        data=curriculum(2)
        self.assertEqual(len(data["lessons"]),7)
        self.assertEqual(len(data["questions"]),8)
        self.assertEqual(len(data["labs"]),7)
        keys=[row["key"] for module in range(3) for row in curriculum(module)["lessons"]]
        self.assertEqual(len(keys),len(set(keys)))
        self.assertEqual(len(keys),21)
        home=self.client.get(reverse("public_learning:ds201_home"), HTTP_HOST=HOST)
        self.assertContains(home,"Module 02")
        self.assertContains(home,'id="practice-02"')
        self.assertContains(home,'name="practice-02-1"')
        for row in data["lessons"]:
            response=self.client.get(reverse("public_learning:ds201_lesson",args=[row["key"]]), HTTP_HOST=HOST)
            self.assertContains(response,row["title"].replace("&","&amp;"))
            self.assertEqual(response["X-Robots-Tag"],"noindex, nofollow")
            self.assertIn("no-store",response["Cache-Control"])
        for key,marker in (("sampling-bias-and-size","data-ds201-sample-size"),("central-limit-and-standard-error","data-ds201-clt"),("confidence-intervals","data-ds201-ci")):
            response=self.client.get(reverse("public_learning:ds201_lesson",args=[key]), HTTP_HOST=HOST)
            self.assertContains(response,marker)
        confidence=self.client.get(reverse("public_learning:ds201_lesson",args=["confidence-intervals"]), HTTP_HOST=HOST)
        self.assertContains(confidence,"330.40")
        self.assertContains(confidence,"<math ")
        previous=self.client.get(reverse("public_learning:ds201_lesson",args=["applied-descriptive-analysis"]), HTTP_HOST=HOST)
        self.assertContains(previous,reverse("public_learning:ds201_lesson",args=["sampling-foundations"]))

    def test_module02_document_parity(self):
        source=Path(__file__).resolve().parents[2]/"docs/ds201/DS201_V1.2_Module_02.md"
        text=source.read_text(encoding="utf-8")
        for row in curriculum(2)["lessons"]:
            self.assertIn(row["markdown"],text)

    def test_module03_classroom_and_cross_module_navigation(self):
        data=curriculum(3)
        self.assertEqual(data["version"],"1.3")
        self.assertEqual(len(data["lessons"]),8)
        self.assertEqual(len(data["questions"]),10)
        self.assertEqual(len(data["labs"]),8)
        keys=[row["key"] for module in range(4) for row in curriculum(module)["lessons"]]
        self.assertEqual(len(keys),29)
        self.assertEqual(len(set(keys)),29)
        home=self.client.get(reverse("public_learning:ds201_home"), HTTP_HOST=HOST)
        self.assertContains(home,"Module 03")
        self.assertContains(home,'id="practice-03"')
        self.assertContains(home,'name="practice-03-1"')
        for row in data["lessons"]:
            response=self.client.get(reverse("public_learning:ds201_lesson",args=[row["key"]]), HTTP_HOST=HOST)
            self.assertContains(response,row["title"])
            self.assertEqual(response["X-Robots-Tag"],"noindex, nofollow")
            self.assertIn("no-store",response["Cache-Control"])
        for key,marker in (("p-values-and-significance","data-ds201-pvalue"),("statistical-errors-and-power","data-ds201-power"),("multiple-testing-and-reporting","data-ds201-multiplicity")):
            response=self.client.get(reverse("public_learning:ds201_lesson",args=[key]), HTTP_HOST=HOST)
            self.assertContains(response,marker)
            self.assertContains(response,"<math ")
        previous=self.client.get(reverse("public_learning:ds201_lesson",args=["applied-statistical-inference"]), HTTP_HOST=HOST)
        self.assertContains(previous,reverse("public_learning:ds201_lesson",args=["hypothesis-foundations"]))

    def test_module03_document_parity(self):
        source=Path(__file__).resolve().parents[2]/"docs/ds201/DS201_V1.3_Module_03.md"
        text=source.read_text(encoding="utf-8")
        for row in curriculum(3)["lessons"]:
            self.assertIn(row["markdown"],text)

    def test_module04_classroom_and_cross_module_navigation(self):
        data=curriculum(4)
        self.assertEqual(data["version"],"1.4")
        self.assertEqual(len(data["lessons"]),8)
        self.assertEqual(len(data["questions"]),10)
        self.assertEqual(len(data["labs"]),8)
        keys=[row["key"] for module in range(5) for row in curriculum(module)["lessons"]]
        self.assertEqual(len(keys),37)
        self.assertEqual(len(set(keys)),37)
        home=self.client.get(reverse("public_learning:ds201_home"), HTTP_HOST=HOST)
        self.assertContains(home,"Module 04")
        self.assertContains(home,'id="practice-04"')
        self.assertContains(home,'name="practice-04-1"')
        for row in data["lessons"]:
            response=self.client.get(reverse("public_learning:ds201_lesson",args=[row["key"]]), HTTP_HOST=HOST)
            self.assertContains(response,row["title"])
            self.assertEqual(response["X-Robots-Tag"],"noindex, nofollow")
            self.assertIn("no-store",response["Cache-Control"])
        for key,marker in (("experimental-randomization","data-ds201-randomize"),("ab-testing","data-ds201-ab"),("experimental-power-and-size","data-ds201-ab-size")):
            response=self.client.get(reverse("public_learning:ds201_lesson",args=[key]), HTTP_HOST=HOST)
            self.assertContains(response,marker)
        ab=self.client.get(reverse("public_learning:ds201_lesson",args=["ab-testing"]), HTTP_HOST=HOST)
        self.assertContains(ab,"0.03549")
        self.assertContains(ab,"<math ")
        size=self.client.get(reverse("public_learning:ds201_lesson",args=["experimental-power-and-size"]), HTTP_HOST=HOST)
        self.assertContains(size,"1,774")
        self.assertContains(size,"<math ")
        previous=self.client.get(reverse("public_learning:ds201_lesson",args=["multiple-testing-and-reporting"]), HTTP_HOST=HOST)
        self.assertContains(previous,reverse("public_learning:ds201_lesson",args=["experimental-design-foundations"]))

    def test_module04_document_parity(self):
        source=Path(__file__).resolve().parents[2]/"docs/ds201/DS201_V1.4_Module_04.md"
        text=source.read_text(encoding="utf-8")
        for row in curriculum(4)["lessons"]:
            self.assertIn(row["markdown"],text)

    def test_module05_classroom_and_cross_module_navigation(self):
        data=curriculum(5)
        self.assertEqual(data["version"],"1.5")
        self.assertEqual(len(data["lessons"]),8)
        self.assertEqual(len(data["questions"]),10)
        self.assertEqual(len(data["labs"]),8)
        keys=[row["key"] for module in range(6) for row in curriculum(module)["lessons"]]
        self.assertEqual(len(keys),45)
        self.assertEqual(len(set(keys)),45)
        home=self.client.get(reverse("public_learning:ds201_home"), HTTP_HOST=HOST)
        self.assertContains(home,"Module 05")
        self.assertContains(home,'id="practice-05"')
        self.assertContains(home,'name="practice-05-1"')
        for row in data["lessons"]:
            response=self.client.get(reverse("public_learning:ds201_lesson",args=[row["key"]]), HTTP_HOST=HOST)
            self.assertContains(response,row["title"])
            self.assertEqual(response["X-Robots-Tag"],"noindex, nofollow")
            self.assertIn("no-store",response["Cache-Control"])
        for key,marker in (("simple-linear-regression","data-ds201-regression"),("multiple-linear-regression","data-ds201-multiple"),("omitted-variable-bias","data-ds201-omitted"),("multicollinearity","data-ds201-vif")):
            response=self.client.get(reverse("public_learning:ds201_lesson",args=[key]), HTTP_HOST=HOST)
            self.assertContains(response,marker)
            self.assertContains(response,"<math ")
        vif=self.client.get(reverse("public_learning:ds201_lesson",args=["multicollinearity"]), HTTP_HOST=HOST)
        self.assertContains(vif,"10.26")
        previous=self.client.get(reverse("public_learning:ds201_lesson",args=["applied-experimental-investigation"]), HTTP_HOST=HOST)
        self.assertContains(previous,reverse("public_learning:ds201_lesson",args=["simple-linear-regression"]))

    def test_module05_document_parity(self):
        source=Path(__file__).resolve().parents[2]/"docs/ds201/DS201_V1.5_Module_05.md"
        text=source.read_text(encoding="utf-8")
        for row in curriculum(5)["lessons"]:
            self.assertIn(row["markdown"],text)

    def test_module06_classroom_and_cross_module_navigation(self):
        data=curriculum(6)
        self.assertEqual(data["version"],"1.6")
        self.assertEqual(len(data["lessons"]),10)
        self.assertEqual(len(data["questions"]),12)
        self.assertEqual(len(data["labs"]),10)
        keys=[row["key"] for module in range(7) for row in curriculum(module)["lessons"]]
        self.assertEqual(len(keys),55)
        self.assertEqual(len(set(keys)),55)
        home=self.client.get(reverse("public_learning:ds201_home"), HTTP_HOST=HOST)
        self.assertContains(home,"Module 06")
        self.assertContains(home,'id="practice-06"')
        self.assertContains(home,'name="practice-06-1"')
        for row in data["lessons"]:
            response=self.client.get(reverse("public_learning:ds201_lesson",args=[row["key"]]), HTTP_HOST=HOST)
            self.assertContains(response,row["title"])
            self.assertEqual(response["X-Robots-Tag"],"noindex, nofollow")
            self.assertIn("no-store",response["Cache-Control"])
        for key,marker in (("eda-duplicates-invalid","data-ds201-eda-quality"),("eda-outlier-investigation","data-ds201-eda-outlier")):
            response=self.client.get(reverse("public_learning:ds201_lesson",args=[key]), HTTP_HOST=HOST)
            self.assertContains(response,marker)
        outlier=self.client.get(reverse("public_learning:ds201_lesson",args=["eda-outlier-investigation"]), HTTP_HOST=HOST)
        self.assertContains(outlier,"10.00 h")
        self.assertContains(outlier,"10.60")
        self.assertContains(outlier,"<math ")
        first=self.client.get(reverse("public_learning:ds201_lesson",args=["eda-foundations"]), HTTP_HOST=HOST)
        self.assertContains(first,"ds201_module06_projects.csv")
        previous=self.client.get(reverse("public_learning:ds201_lesson",args=["applied-econometric-investigation"]), HTTP_HOST=HOST)
        self.assertContains(previous,reverse("public_learning:ds201_lesson",args=["eda-foundations"]))

    def test_module06_document_and_dataset_parity(self):
        source=Path(__file__).resolve().parents[2]/"docs/ds201/DS201_V1.6_Module_06.md"
        text=source.read_text(encoding="utf-8")
        for row in curriculum(6)["lessons"]:
            self.assertIn(row["markdown"],text)
        csv_path=Path(__file__).resolve().parent/"static/learning/ds201_module06_projects.csv"
        self.assertIn(csv_path.read_text(encoding="utf-8").strip(),curriculum(6)["lessons"][0]["markdown"])

    def test_module07_classroom_and_cross_module_navigation(self):
        data=curriculum(7)
        self.assertEqual(data["version"],"1.7")
        self.assertEqual(len(data["lessons"]),7)
        self.assertEqual(len(data["questions"]),10)
        self.assertEqual(len(data["labs"]),7)
        keys=[row["key"] for module in range(8) for row in curriculum(module)["lessons"]]
        self.assertEqual(len(keys),62)
        self.assertEqual(len(set(keys)),62)
        self.assertEqual(sum(len(curriculum(m)["labs"]) for m in range(8)),61)
        home=self.client.get(reverse("public_learning:ds201_home"), HTTP_HOST=HOST)
        self.assertContains(home,"Module 07")
        self.assertContains(home,'id="practice-07"')
        for row in data["lessons"]:
            response=self.client.get(reverse("public_learning:ds201_lesson",args=[row["key"]]), HTTP_HOST=HOST)
            self.assertContains(response,row["title"])
            self.assertEqual(response["X-Robots-Tag"],"noindex, nofollow")
            self.assertIn("no-store",response["Cache-Control"])
        for key,marker in (("practical-significance-communication","data-ds201-practical-threshold"),("effective-data-visualization","data-ds201-chart-baseline")):
            response=self.client.get(reverse("public_learning:ds201_lesson",args=[key]), HTTP_HOST=HOST)
            self.assertContains(response,marker)
        previous=self.client.get(reverse("public_learning:ds201_lesson",args=["eda-capstone"]), HTTP_HOST=HOST)
        self.assertContains(previous,reverse("public_learning:ds201_lesson",args=["statistical-communication-foundations"]))

    def test_module07_document_parity(self):
        source=Path(__file__).resolve().parents[2]/"docs/ds201/DS201_V1.7_Module_07.md"
        text=source.read_text(encoding="utf-8")
        for row in curriculum(7)["lessons"]:
            self.assertIn(row["markdown"],text)
