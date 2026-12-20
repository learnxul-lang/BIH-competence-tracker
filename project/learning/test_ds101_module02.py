import json
import sqlite3
from pathlib import Path
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase, SimpleTestCase, override_settings
from django.urls import reverse
from users.models import User_Registration_Table
from .ds101 import lessons
from .ds101_competency import catalogue, option_order, practice_version, LESSON_KEY
from .models import FoundationPracticeAttempt, LessonSubmission, SubmissionGrade

HOST = "learn.beaconinnovationhub.co.za"
KEY = "ds101-module-02"
ROOT = Path(__file__).parent

@override_settings(ALLOWED_HOSTS=[HOST,"testserver"],BIH_PUBLIC_LEARNING_ENABLED=True)
class SQLTeachingTests(SimpleTestCase):
    def test_all_query_snapshots(self):
        rows = lessons(2)
        self.assertEqual(len(rows),6)
        demos = [chunk["demo"] for row in rows for chunk in row["chunks"] if "demo" in chunk]
        self.assertEqual(len(demos),12)
        _,bank = catalogue(2)
        seed = bank["labs"][0]["fixture"]
        with sqlite3.connect(":memory:") as db:
            db.executescript(seed)
            for demo in demos:
                for case in demo["choices"]:
                    with self.subTest(demo=demo["id"],choice=case["label"]):
                        self.assertEqual([list(r) for r in db.execute(case["sql"])],case["rows"])
        for row in rows:
            url = reverse("public_learning:ds101_lesson",args=[row["key"]])
            response = self.client.get(url,HTTP_HOST=HOST)
            self.assertContains(response,row["title"])
            self.assertContains(response,"data-ds101-sql=",count=2)
            self.assertNotContains(response,"assessor_tests")
            self.assertNotContains(response,"Marking guide")
            self.assertNotContains(response,"Different population")
            self.assertContains(response,"<strong>")
            import re
            count = sum(len(re.findall(r"(?m)^\$\$$",c["markdown"])) for c in row["chunks"]) // 2
            self.assertContains(response,"<math ",count=count)
            self.assertNotRegex(response.content.decode(),r"(?m)^\s*\$\$\s*$")

    def test_all_lab_cases_against_reference(self):
        _,bank = catalogue(2)
        references = json.loads((ROOT/"ds101_module02_reference.json").read_text())
        self.assertEqual(len(bank["questions"]),30)
        self.assertEqual(len(bank["labs"]),6)
        for lab in bank["labs"]:
            cases = lab["public_tests"]+lab["assessor_tests"]
            for case in cases:
                with self.subTest(lab=lab["id"],case=case["name"]):
                    if lab["language"]=="sql":
                        with sqlite3.connect(":memory:") as db:
                            db.executescript(case["setup"])
                            self.assertEqual([list(r) for r in db.execute(references[lab["id"]])],case["expected"])
                    else:
                        namespace = {}
                        exec(compile(references[lab["id"]],"<trusted CI reference>","exec"),namespace)
                        self.assertEqual(namespace[case["function"]](*case["args"]),case["expected"])

@override_settings(ALLOWED_HOSTS=[HOST,"testserver"],BIH_PUBLIC_LEARNING_ENABLED=True)
class SQLCompetencyTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="ds101-module2")
        User_Registration_Table.objects.create(user=self.user,study_path="DS",active_status="approved")
        self.assessor = get_user_model().objects.create_superuser(username="ds101-module2-reviewer")
        self.client.force_login(self.user)
        self.revision,self.bank = catalogue(2)

    def url(self,key):
        return reverse("public_learning:ds101_m02_activity",args=[key])

    def post(self,key,data):
        return self.client.post(self.url(key),{"revision":self.revision,**data},HTTP_HOST=HOST)

    @patch("learning.ds101_competency.participant_foundation",return_value={"passed":True})
    def test_progression_and_isolation(self,mock_foundation):
        old_revision,old_bank = catalogue(1)
        prior = FoundationPracticeAttempt.objects.create(user=self.user,version=practice_version(old_revision),unit="module-01",answers={},correct=25,total=25)
        answers = {q["id"]:str(option_order(self.user,self.revision,q["id"]).index(q["answer"])) for q in self.bank["questions"]}
        self.assertEqual(self.post("practice",answers).status_code,302)
        self.assertEqual(FoundationPracticeAttempt.objects.get(user=self.user,version=practice_version(self.revision,2)).correct,30)
        payload={"action":"submit","answer":"SELECT 1","reflection":"Synthetic investigation","evidence_url":"https://github.com/example/synthetic"}
        self.assertEqual(self.post("lab001",payload).status_code,403)
        for key in [l["id"] for l in old_bank["labs"]]+["assessment"]:
            row=LessonSubmission.objects.create(user=self.user,lesson_key=LESSON_KEY,revision=old_revision,activity_key=key,status="submitted",activity_title=key,lesson_title="Module 01")
            SubmissionGrade.objects.create(submission=row,grader=self.assessor,practical=50,defence=24,documentation=8,feedback="Verified")
        lab=self.client.get(self.url("lab001"),HTTP_HOST=HOST)
        self.assertContains(lab,"data-eng-test")
        self.assertNotContains(lab,"Different population")
        self.assertEqual(self.post("assessment",{"action":"submit"}).status_code,403)
        for lab in self.bank["labs"]:
            self.assertEqual(self.post(lab["id"],payload).status_code,302)
            record=LessonSubmission.objects.get(user=self.user,lesson_key=KEY,activity_key=lab["id"])
            self.assertEqual(record.python_exercise.language,lab["language"])
            self.assertFalse(record.grades.exists())
            SubmissionGrade.objects.create(submission=record,exercise=record.python_exercise,grader=self.assessor,practical=50,defence=24,documentation=8,feedback="Verified")
        self.assertContains(self.client.get(self.url("assessment"),HTTP_HOST=HOST),"Six individualised questions")
        self.assertEqual(self.post("assessment",{"action":"submit",**{f"response{i}":"Independent evidence" for i in range(1,7)}}).status_code,302)
        record=LessonSubmission.objects.get(user=self.user,lesson_key=KEY,activity_key="assessment")
        SubmissionGrade.objects.create(submission=record,exercise=record.python_exercise,grader=self.assessor,practical=50,defence=24,documentation=8,feedback="Verified")
        self.assertContains(self.client.get(self.url("assessment"),HTTP_HOST=HOST),"Module 02 competency verified")
        prior.refresh_from_db()
        self.assertEqual(prior.correct,25)
        self.assertEqual(LessonSubmission.objects.filter(user=self.user,lesson_key=LESSON_KEY).count(),5)
