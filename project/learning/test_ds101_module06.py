import ast
import json
import re
from pathlib import Path
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase, SimpleTestCase, override_settings
from django.urls import reverse
from django.utils.html import escape
from users.models import User_Registration_Table
from .ds101 import lessons
from .ds101_competency import catalogue, option_order, practice_version, module_verified
from .models import FoundationPracticeAttempt, LessonSubmission, SubmissionGrade

HOST = "learn.beaconinnovationhub.co.za"
KEY = "ds101-module-06"
ROOT = Path(__file__).parent

@override_settings(ALLOWED_HOSTS=[HOST,"testserver"],BIH_PUBLIC_LEARNING_ENABLED=True)
class ProbabilityTeachingTests(SimpleTestCase):
    def test_public_content_and_contracts(self):
        rows=lessons(6)
        self.assertEqual(len(rows),7)
        self.assertEqual(sum("probability" in c for r in rows for c in r["chunks"]),12)
        for row in rows:
            response=self.client.get(reverse("public_learning:ds101_lesson",args=[row["key"]]),HTTP_HOST=HOST)
            self.assertContains(response,escape(row["title"]))
            self.assertContains(response,"data-ds101-probability=",count=sum("probability" in c for c in row["chunks"]))
            self.assertContains(response,"<strong>")
            self.assertNotContains(response,"assessor_tests")
            apps=[c["application"] for c in row["chunks"] if "application" in c]
            self.assertGreaterEqual(len(apps),2)
            self.assertContains(response,"data-ds101-application=",count=len(apps))
            for app in apps:
                self.assertContains(response,escape(app["industry"]))
                self.assertTrue(app["source_items"] and app["result_items"])
            count=0
            for chunk in row["chunks"]:
                md=chunk["markdown"]
                count+=len(re.findall(r"(?m)^\$\$$",md))//2
                for code in re.findall(r"\x60\x60\x60python\n([\s\S]*?)\x60\x60\x60",md):
                    ast.parse(code)
            self.assertContains(response,"<math ",count=count)
    def test_reference_contracts(self):
        _,bank=catalogue(6)
        self.assertEqual(len(bank["questions"]),35)
        self.assertEqual(len(bank["labs"]),7)
        references=json.loads((ROOT/"ds101_module06_reference.json").read_text())
        for lab in bank["labs"]:
            ns={}
            exec(compile(references[lab["id"]],"<trusted CI reference>","exec"),ns)
            for case in lab["public_tests"]+lab["assessor_tests"]:
                with self.subTest(lab=lab["id"],case=case["name"]):
                    self.assertEqual(ns[case["function"]](*case["args"]),case["expected"])

@override_settings(ALLOWED_HOSTS=[HOST,"testserver"],BIH_PUBLIC_LEARNING_ENABLED=True)
class ProbabilityCompetencyTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="ds101-module6")
        User_Registration_Table.objects.create(user=self.user,study_path="DS",active_status="approved")
        self.assessor=get_user_model().objects.create_superuser(username="ds101-module6-reviewer")
        self.client.force_login(self.user)
        self.revision,self.bank=catalogue(6)

    def url(self,key):
        return reverse("public_learning:ds101_m06_activity",args=[key])

    def post(self,key,data):
        return self.client.post(self.url(key),{"revision":self.revision,**data},HTTP_HOST=HOST)

    def verify_previous(self,module):
        revision,bank=catalogue(module)
        total=len(bank["questions"])
        FoundationPracticeAttempt.objects.create(user=self.user,version=practice_version(revision,module),unit=f"module-{module:02}",answers={},correct=total,total=total)
        for key in [l["id"] for l in bank["labs"]]+["assessment"]:
            row=LessonSubmission.objects.create(user=self.user,lesson_key=f"ds101-module-{module:02}",revision=revision,activity_key=key,status="submitted",activity_title=key,lesson_title="Prior module")
            SubmissionGrade.objects.create(submission=row,grader=self.assessor,practical=50,defence=24,documentation=8,feedback="Verified")

    @patch("learning.ds101_competency.participant_foundation",return_value={"passed":True})
    def test_progression_and_assessor_verified_results(self,mock_foundation):
        answers={q["id"]:str(option_order(self.user,self.revision,q["id"]).index(q["answer"])) for q in self.bank["questions"]}
        self.assertEqual(self.post("practice",answers).status_code,302)
        payload={"action":"submit","answer":"def solution(): pass","reflection":"Synthetic investigation","evidence_url":"https://github.com/example/synthetic"}
        self.assertEqual(self.post("lab001",payload).status_code,403)
        self.verify_previous(1)
        self.assertEqual(self.post("lab001",payload).status_code,403)
        self.verify_previous(2)
        self.assertEqual(self.post("lab001",payload).status_code,403)
        self.verify_previous(3)
        self.assertEqual(self.post("lab001",payload).status_code,403)
        self.verify_previous(4)
        self.assertEqual(self.post("lab001",payload).status_code,403)
        self.verify_previous(5)
        self.assertContains(self.client.get(self.url("lab001"),HTTP_HOST=HOST),"data-python-test")
        self.assertEqual(self.post("assessment",{"action":"submit"}).status_code,403)
        for lab in self.bank["labs"]:
            self.assertEqual(self.post(lab["id"],payload).status_code,302)
            record=LessonSubmission.objects.get(user=self.user,lesson_key=KEY,activity_key=lab["id"])
            self.assertFalse(record.grades.exists())
            SubmissionGrade.objects.create(submission=record,exercise=record.python_exercise,grader=self.assessor,practical=50,defence=24,documentation=8,feedback="Verified")
        responses={f"response{i}":"Independent answer" for i in range(1,7)}
        self.assertEqual(self.post("assessment",{"action":"submit",**responses}).status_code,400)
        self.assertEqual(self.post("assessment",{"action":"submit","evidence_url":"https://github.com/example/project","reflection":"Verified findings",**responses}).status_code,302)
        record=LessonSubmission.objects.get(user=self.user,lesson_key=KEY,activity_key="assessment")
        SubmissionGrade.objects.create(submission=record,exercise=record.python_exercise,grader=self.assessor,practical=50,defence=24,documentation=8,feedback="Verified")
        self.assertTrue(module_verified(self.user,6))
        self.assertContains(self.client.get(self.url("assessment"),HTTP_HOST=HOST),"Module 06 competency verified")
        self.assertEqual(LessonSubmission.objects.filter(user=self.user,lesson_key="ds101-module-01").count(),5)
        self.assertEqual(LessonSubmission.objects.filter(user=self.user,lesson_key="ds101-module-02").count(),7)
        self.assertEqual(LessonSubmission.objects.filter(user=self.user,lesson_key="ds101-module-03").count(),6)
        self.assertEqual(LessonSubmission.objects.filter(user=self.user,lesson_key="ds101-module-04").count(),8)

        self.assertEqual(LessonSubmission.objects.filter(user=self.user,lesson_key="ds101-module-05").count(),8)
