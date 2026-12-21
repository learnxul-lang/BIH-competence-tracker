from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from users.models import User_Registration_Table
from .ds101_competency import catalogue, LESSON_KEY, VERSION, assessment_prompts, option_order, practice_version
from .models import FoundationPracticeAttempt, LessonSubmission, SubmissionGrade

HOST = "learn.beaconinnovationhub.co.za"

@override_settings(ALLOWED_HOSTS=[HOST,"testserver"], BIH_PUBLIC_LEARNING_ENABLED=True)
class DS101CompetencyTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(username="ds101-learner")
        self.assessor = get_user_model().objects.create_superuser(username="ds101-assessor")
        self.client.force_login(self.user)
        self.revision, self.data = catalogue()

    def url(self, activity):
        return reverse("public_learning:ds101_activity", args=[activity])

    def get(self, activity):
        return self.client.get(self.url(activity), HTTP_HOST=HOST)

    def post(self, activity, payload):
        return self.client.post(self.url(activity), {"revision":self.revision, **payload}, HTTP_HOST=HOST)

    def practice(self):
        return self.post("practice", {q["id"]:str(option_order(self.user,self.revision,q["id"]).index(q["answer"])) for q in self.data["questions"]})

    def test_practice_labs_assessment_and_grade_isolation(self):
        self.assertContains(self.get("practice"), "Practice centre")
        self.assertEqual(self.post("lab001", {"action":"submit","answer":"x"}).status_code,403)
        old = FoundationPracticeAttempt.objects.create(user=self.user,version="old-cdf",unit="lab-01",answers={},correct=2,total=3)
        self.assertEqual(self.practice().status_code,302)
        self.assertEqual(FoundationPracticeAttempt.objects.get(version=practice_version(self.revision)).correct,25)
        old.refresh_from_db()
        self.assertEqual(old.correct,2)
        self.assertContains(self.get("lab001"), "data-python-test")
        self.assertEqual(self.post("assessment", {"action":"submit"}).status_code,403)
        for lab in self.data["labs"]:
            payload = {"action":"submit","answer":"def solution(): pass","reflection":"Synthetic investigation","evidence_url":"https://github.com/example/synthetic"}
            self.assertEqual(self.post(lab["id"],payload).status_code,302)
            self.assertEqual(self.post(lab["id"],payload).status_code,400)
            record = LessonSubmission.objects.get(lesson_key=LESSON_KEY,activity_key=lab["id"])
            self.assertEqual(record.python_exercise.public_tests,lab["public_tests"])
            SubmissionGrade.objects.create(submission=record,exercise=record.python_exercise,grader=self.assessor,practical=50,defence=24,documentation=8,feedback="Independent review")
        self.assertContains(self.get("assessment"), "Six individualised questions")
        self.assertEqual(self.post("assessment", {"action":"submit",**{f"response{i}":"Independent answer" for i in range(1,7)}}).status_code,302)
        assessment = LessonSubmission.objects.get(lesson_key=LESSON_KEY,activity_key="assessment")
        self.assertIn(assessment_prompts(self.user,self.revision)[0],assessment.answer)
        self.assertIn("Q3 /8:",assessment.python_exercise.rubric)
        self.assertNotContains(self.get("assessment"),"Q3 /8:")
        SubmissionGrade.objects.create(submission=assessment,exercise=assessment.python_exercise,grader=self.assessor,practical=50,defence=24,documentation=8,feedback="Independent review")
        self.assertContains(self.get("assessment"), "Module 01 competency verified")
        self.client.force_login(self.assessor)
        self.assertNotContains(self.get("lab001"), "Synthetic investigation")
        self.assertFalse(LessonSubmission.objects.filter(user=self.assessor,lesson_key=LESSON_KEY).exists())

    def test_access_and_stale_version(self):
        self.assertEqual(self.post("practice", {"revision":"old"}).status_code,400)
        self.client.logout()
        self.assertNotEqual(self.get("practice").status_code,200)
        user = get_user_model().objects.create_user(username="not-ds")
        User_Registration_Table.objects.create(user=user,study_path="DE",active_status="approved")
        self.client.force_login(user)
        self.assertEqual(self.get("practice").status_code,403)

    def test_contract_references(self):
        from .ds101_reference import demand_summary, inventory, defect_report, delivery_report
        functions = {f.__name__:f for f in (demand_summary,inventory,defect_report,delivery_report)}
        for lab in self.data["labs"]:
            for case in lab["public_tests"] + lab["assessor_tests"]:
                with self.subTest(lab=lab["id"],case=case["name"]):
                    self.assertEqual(functions[case["function"]](*case["args"]),case["expected"])

    def test_independent_teaching_code_and_sql_fixtures(self):
        import ast
        import re
        import sqlite3
        from .ds101 import lessons
        widget_examples = 0
        worked_examples = 0
        for row in lessons():
            for chunk in row["chunks"]:
                for code in re.findall(r"\x60\x60\x60python\n([\s\S]*?)\x60\x60\x60",chunk["markdown"]):
                    ast.parse(code)
                    if chunk["markdown"].startswith("### Worked industry investigation"):
                        worked_examples += 1
                        self.assertIn("assert ",code)
                    else:
                        widget_examples += 1
                        self.assertIn("import ipywidgets",code)
                for sql in re.findall(r"\x60\x60\x60sql\n([\s\S]*?)\x60\x60\x60",chunk["markdown"]):
                    with sqlite3.connect(":memory:") as db:
                        statements = [s.strip() for s in sql.split(";") if s.strip()]
                        result = None
                        for statement in statements:
                            cursor = db.execute(statement)
                            if cursor.description:
                                result = cursor.fetchall()
                        expected = [(9,3)] if "ds101_demo_attendance" in sql else [("A",2,50.0),("B",1,100.0)]
                        self.assertEqual(result,expected)
        self.assertEqual(widget_examples,11)
        self.assertEqual(worked_examples,5)

    def test_failed_attempt_reopens_without_overwriting_grade(self):
        self.practice()
        payload = {"action":"submit","answer":"code","reflection":"findings","evidence_url":"https://github.com/example/synthetic"}
        self.post("lab001",payload)
        first = LessonSubmission.objects.get(lesson_key=LESSON_KEY,activity_key="lab001")
        grade = SubmissionGrade.objects.create(submission=first,exercise=first.python_exercise,grader=self.assessor,practical=20,defence=10,documentation=5,feedback="Reassess")
        self.assertEqual(self.post("lab001",{"action":"retry","attempt":str(first.pk)}).status_code,302)
        self.assertEqual(self.post("lab001",payload).status_code,302)
        first.refresh_from_db()
        self.assertEqual(first.status,"submitted")
        self.assertEqual(first.grades.first().pk,grade.pk)
        self.assertTrue(LessonSubmission.objects.filter(lesson_key=LESSON_KEY,activity_key="lab001-2",status="submitted").exists())

    def test_prerequisite_and_assessor_controls(self):
        learner = get_user_model().objects.create_user(username="ds101-approved")
        User_Registration_Table.objects.create(user=learner,study_path="DS",active_status="approved")
        self.client.force_login(learner)
        self.assertContains(self.get("practice"),"Practice centre")
        self.assertEqual(self.post("lab001",{"action":"submit","answer":"x"}).status_code,403)
        self.client.force_login(self.user)
        self.practice()
        self.post("lab001",{"action":"submit","answer":"code","reflection":"findings","evidence_url":"https://github.com/example/synthetic"})
        record = LessonSubmission.objects.get(user=self.user,lesson_key=LESSON_KEY,activity_key="lab001")
        grade_url = reverse("learning:grade_submission",args=[record.pk])
        self.assertEqual(self.client.get(grade_url,HTTP_HOST=HOST).status_code,404)
        self.client.force_login(self.assessor)
        self.assertContains(self.client.get(grade_url,HTTP_HOST=HOST),"Versioned rubric")
        self.assertEqual(self.client.post(grade_url,{"practical":50,"defence":24,"documentation":8,"feedback":"Independent verification","test_evidence":"Observed tests and defence","confirm":"on","last_grade":""},HTTP_HOST=HOST).status_code,302)
        self.assertEqual(record.grades.first().total,82)
