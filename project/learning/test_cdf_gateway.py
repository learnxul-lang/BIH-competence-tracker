from types import SimpleNamespace
from django.test import SimpleTestCase, TestCase, override_settings
from django.contrib.auth import get_user_model
from django.urls import reverse
from unittest.mock import patch
from datetime import timedelta
from django.utils import timezone
from users.models import User_Registration_Table
from .cdf_gateway import qualification, eligibility_from_rows
from .models import CDFGatewayTheoryAttempt, CDFGatewayTheoryGrade, LessonSubmission

class PolicyTests(SimpleTestCase):
    def test_aggregate_and_section_floors(self):
        self.assertTrue(qualification(dict(A=15,B=27,C=23,D=10), True)["passed"])
        self.assertFalse(qualification(dict(A=11,B=35,C=30,D=15), True)["passed"])
        self.assertFalse(qualification(dict(A=12,B=21,C=18,D=9), True)["passed"])
        self.assertFalse(qualification(dict(A=20,B=35,C=30), True)["passed"])
        self.assertFalse(qualification(dict(A=20,B=35,C=30,D=15), False)["passed"])
        for marks in (dict(A=21), dict(A=True), dict(E=1), dict(A=-1)):
            with self.assertRaises(ValueError):
                qualification(marks, True)

    def test_submitted_not_verified(self):
        rows = [dict(kind="lab", key=f"lab-{i:02}", mastered=True, mark=65,
                     record=SimpleNamespace(status="submitted")) for i in range(1,35)]
        rows += [dict(kind="phase", key=f"phase-{i}", mark=65,
                      record=SimpleNamespace(status="submitted")) for i in range(1,7)]
        self.assertTrue(eligibility_from_rows(rows)["eligible"])
        rows[0]["mark"] = None
        self.assertFalse(eligibility_from_rows(rows)["eligible"])
        rows[0]["mark"] = 64
        self.assertFalse(eligibility_from_rows(rows)["eligible"])
        rows[0]["mark"] = 65
        rows[0]["mastered"] = False
        self.assertFalse(eligibility_from_rows(rows)["eligible"])
        rows[0]["mastered"] = True
        rows[34]["mark"] = 64
        self.assertFalse(eligibility_from_rows(rows)["eligible"])

HOST = "learn.beaconinnovationhub.co.za"
@override_settings(ALLOWED_HOSTS=[HOST,"testserver"], BIH_PUBLIC_LEARNING_ENABLED=True,
                   BIH_CDF_GATEWAY_PILOT_ENABLED=True)
class TheoryPilotTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="cdf-pilot")
        User_Registration_Table.objects.create(user=self.user, study_path="DS", active_status="approved")
        self.other = get_user_model().objects.create_user(username="cdf-other")
        User_Registration_Table.objects.create(user=self.other, study_path="DE", active_status="approved")
        self.reviewer = get_user_model().objects.create_superuser(username="cdf-reviewer", password="test-only")
        self.client.force_login(self.user)
        self.mock = patch("learning.cdf_gateway_views.eligibility", return_value={
            "eligible": True, "mastered":34,"labs_passed":34,"phases_passed":6})
        self.checks = self.mock.start()
        self.addCleanup(self.mock.stop)

    def post(self, name, data, args=()):
        return self.client.post(reverse("learning:cdf_gateway_"+name,args=args), data, HTTP_HOST=HOST)

    def get(self, name, args=()):
        return self.client.get(reverse("learning:cdf_gateway_"+name,args=args), HTTP_HOST=HOST)

    def test_gate_and_explicit_start(self):
        with override_settings(BIH_CDF_GATEWAY_PILOT_ENABLED=False):
            self.assertEqual(self.get("theory").status_code,404)
        self.assertEqual(self.get("dashboard").status_code,200)
        self.assertEqual(self.get("theory").status_code,200)
        self.assertFalse(CDFGatewayTheoryAttempt.objects.exists())
        self.checks.return_value["eligible"] = False
        self.assertEqual(self.post("theory",{"action":"start"}).status_code,403)
        self.checks.return_value["eligible"] = True
        self.assertEqual(self.post("theory",{"action":"start"}).status_code,302)
        self.assertEqual(self.post("theory",{"action":"start"}).status_code,302)
        row=CDFGatewayTheoryAttempt.objects.get()
        self.assertEqual(row.deadline-row.started_at,timedelta(minutes=45))
        self.assertEqual(sum(q["maximum"] for q in row.questions),20)
        self.assertEqual(CDFGatewayTheoryAttempt.objects.count(),1)

    def test_submission_and_marking(self):
        self.post("theory",{"action":"start"})
        row=CDFGatewayTheoryAttempt.objects.get()
        args=[row.pk]
        payload=dict(action="save",revision="0",**{f"q{i}":"My response" for i in range(1,6)})
        page=self.get("theory_attempt",args)
        self.assertNotContains(page,row.reviewer_rubric[0]["criterion"])
        self.assertEqual(self.post("theory_attempt",payload,args).status_code,302)
        self.assertEqual(self.post("theory_attempt",payload,args).status_code,409)
        self.client.force_login(self.other)
        self.assertEqual(self.get("theory_attempt",args).status_code,404)
        self.client.force_login(self.user)
        self.assertEqual(self.post("theory_attempt",payload|{"action":"submit","revision":"1"},args).status_code,302)
        self.assertEqual(self.post("theory_attempt",payload|{"revision":"2"},args).status_code,409)
        self.assertEqual(self.get("theory_review",args).status_code,403)
        self.client.force_login(self.reviewer)
        grade=dict(feedback="Independently verified.",**{f"q{i}":"4" for i in range(1,6)})
        self.assertEqual(self.post("theory_review",grade|{"q1":"5"},args).status_code,400)
        self.assertEqual(self.post("theory_review",grade,args).status_code,302)
        self.assertEqual(CDFGatewayTheoryGrade.objects.get().total,20)
        self.assertEqual(self.post("theory_review",grade,args).status_code,409)
        self.assertFalse(LessonSubmission.objects.exists())

    def test_expired_late_response_discarded(self):
        self.post("theory",{"action":"start"})
        row=CDFGatewayTheoryAttempt.objects.get()
        now=timezone.now()
        row.started_at=now-timedelta(hours=2)
        row.deadline=now-timedelta(hours=1)
        row.save(update_fields=["started_at","deadline"])
        data=dict(action="submit",revision="0",**{f"q{i}":"late" for i in range(1,6)})
        self.assertEqual(self.post("theory_attempt",data,[row.pk]).status_code,302)
        row.refresh_from_db()
        self.assertEqual(row.status,"expired")
        self.assertEqual(row.answers,{})
