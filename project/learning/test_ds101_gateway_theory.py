from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase, Client, override_settings
from django.urls import reverse
from django.utils import timezone
from users.models import RoleGrant, User_Registration_Table
from .models import GatewayTheoryAttempt, GatewayTheoryGrade, LessonSubmission, SubmissionGrade
from .ds101_gateway_theory import issue_questions, MAX_MARKS

HOST = "learn.beaconinnovationhub.co.za"
NS = "public_learning:ds101_gateway_theory"

@override_settings(ALLOWED_HOSTS=[HOST,"testserver"], BIH_PUBLIC_LEARNING_ENABLED=True, BIH_DS101_GATEWAY_THEORY_ENABLED=True)
class TheoryGatewayTests(TestCase):
    def setUp(self):
        self.user = self.participant("gateway-learner")
        self.other = self.participant("gateway-other")
        self.assessor = self.participant("gateway-assessor")
        RoleGrant.objects.create(user=self.assessor, role=RoleGrant.Role.ASSESSOR)
        self.staff = get_user_model().objects.create_user(username="gateway-staff", is_staff=True)
        self.client.force_login(self.user)
        self.foundation = patch("learning.ds101_gateway_views.participant_foundation", return_value={"passed":True})
        self.modules = patch("learning.ds101_gateway_views.module_verified", return_value=True)
        self.foundation_mock = self.foundation.start()
        self.modules_mock = self.modules.start()
        self.addCleanup(self.foundation.stop)
        self.addCleanup(self.modules.stop)

    def participant(self, name):
        user = get_user_model().objects.create_user(username=name)
        User_Registration_Table.objects.create(user=user, study_path="DS", active_status="approved")
        return user

    def get(self, url):
        return self.client.get(url, HTTP_HOST=HOST)

    def post(self, url, data):
        return self.client.post(url, data, HTTP_HOST=HOST)

    def start(self):
        response = self.post(reverse(NS), {"action":"start"})
        self.assertEqual(response.status_code,302)
        return GatewayTheoryAttempt.objects.get(user=self.user)

    def answers(self, revision=0, action="save", text="My reasoning"):
        return dict(action=action, revision=str(revision), **{f"q{i}":text for i in range(1,7)})

    def grade_data(self):
        return dict(feedback="Independently verified written evidence.", **{f"q{i+1}":str(m) for i,m in enumerate(MAX_MARKS)})

    def test_same_origin_browser_form_csrf_contract(self):
        secure = Client(enforce_csrf_checks=True)
        secure.force_login(self.user)
        url = reverse(NS)
        page = secure.get(url, HTTP_HOST=HOST, secure=True)
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page["Referrer-Policy"], "same-origin")
        token = secure.cookies["csrftoken"].value
        data = {"action": "start", "csrfmiddlewaretoken": token}
        self.assertEqual(secure.post(url, data, HTTP_HOST=HOST, secure=True,
                                     HTTP_ORIGIN="null").status_code, 403)
        self.assertEqual(secure.post(url, data, HTTP_HOST=HOST, secure=True,
                                     HTTP_ORIGIN="https://outside.example").status_code, 403)
        self.assertEqual(secure.post(url, data, HTTP_HOST=HOST, secure=True,
                                     HTTP_ORIGIN="https://" + HOST).status_code, 302)

    def test_default_gate_eligibility_and_csrf(self):
        url = reverse(NS)
        with override_settings(BIH_DS101_GATEWAY_THEORY_ENABLED=False):
            self.assertEqual(self.get(url).status_code,404)
            self.assertEqual(self.post(url,{"action":"start"}).status_code,404)
        self.assertEqual(self.client.get(url,HTTP_HOST="testserver").status_code,404)
        self.client.logout()
        self.assertEqual(self.get(url).status_code,403)
        self.client.force_login(self.user)
        self.foundation_mock.return_value={"passed":False}
        self.assertEqual(self.post(url,{"action":"start"}).status_code,403)
        self.foundation_mock.return_value={"passed":True}
        self.modules_mock.side_effect=lambda user,m:m!=6
        self.assertEqual(self.post(url,{"action":"start"}).status_code,403)
        self.modules_mock.side_effect=None
        secure=Client(enforce_csrf_checks=True)
        secure.force_login(self.user)
        self.assertEqual(secure.post(url,{"action":"start"},HTTP_HOST=HOST).status_code,403)
        self.assertEqual(GatewayTheoryAttempt.objects.count(),0)

    def test_snapshot_draft_submission_privacy_and_marking(self):
        self.assertEqual(self.get(reverse(NS)).status_code,200)
        self.assertFalse(GatewayTheoryAttempt.objects.exists())
        row=self.start()
        self.assertEqual(row.deadline-row.started_at,timedelta(minutes=60))
        self.assertEqual(self.start().pk,row.pk)
        self.assertEqual(GatewayTheoryAttempt.objects.count(),1)
        url=reverse(NS+"_attempt",args=[row.pk])
        review=reverse(NS+"_review",args=[row.pk])
        page=self.get(url)
        self.assertContains(page,row.questions[0]["prompt"])
        self.assertNotContains(page,row.reviewer_rubric[0]["criterion"])
        self.assertIn("no-store",page["Cache-Control"])
        self.assertIn("noindex",page["X-Robots-Tag"])
        self.assertEqual(self.post(url,self.answers(text="<script>not code</script>")).status_code,302)
        self.assertContains(self.get(url),"&lt;script&gt;not code&lt;/script&gt;")
        self.assertEqual(self.post(url,self.answers()).status_code,409)
        self.assertEqual(self.post(url,self.answers(revision=1,text="x"*2501)).status_code,400)
        self.client.force_login(self.other)
        self.assertEqual(self.get(url).status_code,404)
        self.assertEqual(self.post(url,self.answers(revision=1)).status_code,404)
        self.assertEqual(self.get(review).status_code,403)
        self.client.force_login(self.assessor)
        self.assertEqual(self.get(review).status_code,403)
        self.client.force_login(self.user)
        self.assertEqual(self.post(url,self.answers(revision=1,action="submit")).status_code,302)
        row.refresh_from_db()
        self.assertEqual(row.status,"submitted")
        self.assertEqual(row.answers["q1"],"My reasoning")
        self.assertEqual(self.post(url,self.answers(revision=2)).status_code,409)
        self.assertFalse(GatewayTheoryGrade.objects.exists())
        self.client.force_login(self.staff)
        self.assertEqual(self.get(review).status_code,403)
        self.client.force_login(self.assessor)
        self.assertContains(self.get(review),row.reviewer_rubric[0]["criterion"])
        self.assertEqual(self.post(review,self.grade_data()|{"q1":"4"}).status_code,400)
        self.assertEqual(self.post(review,self.grade_data()|{"feedback":""}).status_code,400)
        self.assertEqual(self.post(review,self.grade_data()).status_code,302)
        self.assertEqual(GatewayTheoryGrade.objects.get(attempt=row).total,15)
        self.assertEqual(self.post(review,self.grade_data()).status_code,409)
        self.client.force_login(self.user)
        self.assertContains(self.get(url),"Verified theory result: 15/15")
        self.assertNotContains(self.get(url),row.reviewer_rubric[0]["criterion"])
        RoleGrant.objects.create(user=self.user,role=RoleGrant.Role.ASSESSOR)
        self.assertEqual(self.get(review).status_code,404)
        self.assertFalse(LessonSubmission.objects.exists())
        self.assertFalse(SubmissionGrade.objects.exists())

    def test_deadline_discards_late_payload(self):
        row=self.start()
        url=reverse(NS+"_attempt",args=[row.pk])
        review=reverse(NS+"_review",args=[row.pk])
        self.assertEqual(self.post(url,self.answers(text="Saved before deadline")).status_code,302)
        with patch("learning.ds101_gateway_views.now",return_value=row.deadline):
            self.assertContains(self.get(url),"Time ended")
            self.assertEqual(self.post(url,self.answers(revision=1,action="submit",text="Late answer")).status_code,302)
        row.refresh_from_db()
        self.assertEqual(row.answers["q1"],"Saved before deadline")
        self.assertEqual(row.status,"expired")
        self.assertEqual(row.submitted_at,row.deadline)
        self.client.force_login(self.assessor)
        self.assertContains(self.get(review),"Saved before deadline")
        self.assertEqual(self.post(review,self.grade_data()).status_code,302)

    def test_question_contract(self):
        q,r=issue_questions(1,"fixed")
        self.assertEqual((q,r),issue_questions(1,"fixed"))
        self.assertNotEqual(q,issue_questions(2,"fixed")[0])
        self.assertEqual([x["maximum"] for x in q],list(MAX_MARKS))
        self.assertEqual(sum(x["maximum"] for x in q),15)
        self.assertEqual([x["key"] for x in q],[x["key"] for x in r])
        self.assertTrue(all("criterion" not in x for x in q))
