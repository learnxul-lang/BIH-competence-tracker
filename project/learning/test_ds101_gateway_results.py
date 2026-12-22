from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase, SimpleTestCase, Client, override_settings
from django.urls import reverse
from django.utils import timezone
from users.models import User_Registration_Table
from .ds101_gateway_results import (evaluate, source_grades, summary, fingerprint,
    progression_eligible, finalise, VERSION, A_VERSION, B_VERSION, C_VERSION, DE_VERSION)
from .models import (GatewayTheoryAttempt, GatewayTheoryGrade, GatewayPracticalAttempt,
    GatewayPracticalGrade, GatewayProjectAttempt, GatewayProjectGrade, GatewaySupervisedSession,
    GatewayDefenceGrade, GatewayLiveCodingGrade, GatewayFinalResult)

HOST = "learn.beaconinnovationhub.co.za"
NS = "public_learning:ds101_gateway_results"


class DecisionTests(SimpleTestCase):
    def test_boundaries(self):
        self.assertTrue(evaluate(dict(A=9,B=12,C=39,D=9,E=6))["competent"])
        self.assertFalse(evaluate(dict(A=9,B=12,C=38,D=9,E=6))["competent"])
        self.assertFalse(evaluate(dict(A=8,B=20,C=40,D=15,E=10))["competent"])
        self.assertEqual(evaluate(dict(A=0,B=0,C=0,D=0,E=0))["total"],0)
        p=evaluate(dict(A=12,B=16,C=23,D=None,E=None))
        self.assertTrue(p["section_blocked"])
        self.assertIsNone(p["total"])
        self.assertFalse(p["complete"])
        with self.assertRaises(ValueError):
            evaluate(dict(A=16,B=20,C=40,D=15,E=10))


@override_settings(ALLOWED_HOSTS=[HOST,"testserver"], BIH_PUBLIC_LEARNING_ENABLED=True,
    BIH_DS101_GATEWAY_RESULTS_ENABLED=True, BIH_DS201_PROGRESSION_ENABLED=False)
class ResultsTests(TestCase):
    def setUp(self):
        U=get_user_model()
        self.candidate=U.objects.create_user(username="final-candidate")
        self.other=U.objects.create_user(username="final-other")
        self.reviewer=U.objects.create_superuser(username="final-reviewer")
        self.moderator=U.objects.create_superuser(username="final-moderator")
        self.staff=U.objects.create_user(username="final-staff",is_staff=True)
        for u in (self.candidate,self.other):
            User_Registration_Table.objects.create(user=u,study_path="DS",active_status="approved")
        for name,value in (("participant_foundation",{"passed":True}),("module_verified",True)):
            p=patch("learning.ds101_gateway_supervised_views."+name,return_value=value)
            p.start();self.addCleanup(p.stop)
        now=timezone.now()
        timing=dict(started_at=now-timedelta(days=2),deadline=now+timedelta(days=1),submitted_at=now,status="submitted")
        a=GatewayTheoryAttempt.objects.create(user=self.candidate,version=A_VERSION,questions=[],reviewer_rubric=[],**timing)
        b=GatewayPracticalAttempt.objects.create(user=self.candidate,version=B_VERSION,questions=[],reviewer_rubric=[],**timing)
        c=GatewayProjectAttempt.objects.create(user=self.candidate,version=C_VERSION,rubric=[],**timing)
        common=dict(reviewer=self.reviewer,marks={},feedback="Reviewed")
        self.a=GatewayTheoryGrade.objects.create(attempt=a,total=12,**common)
        self.b=GatewayPracticalGrade.objects.create(attempt=b,total=16,verification={},**common)
        self.c=GatewayProjectGrade.objects.create(attempt=c,total=32,verification={},repository_verified=True,**common)
        s=GatewaySupervisedSession.objects.create(project=c,assessor=self.reviewer,scheduled_by=self.moderator,version=DE_VERSION,
            scheduled_at=now,phase="coding_done",defence_questions=[],challenge={},private_control={"secret":"PRIVATE_CONTROL_SENTINEL_DS101_206"})
        self.d=GatewayDefenceGrade.objects.create(session=s,total=12,verification={},**common)
        self.e=GatewayLiveCodingGrade.objects.create(session=s,total=8,verification={},**common)
        self.url=reverse(NS+"_moderate",args=[self.candidate.pk])
    def revision(self):
        return fingerprint(summary(source_grades(self.candidate)))
    def post(self,user,revision=None):
        self.client.force_login(user)
        return self.client.post(self.url,dict(revision=revision or self.revision(),note="Independent moderation complete"),HTTP_HOST=HOST)
    def test_lock_transcript_progression_and_drift(self):
        self.assertEqual(self.post(self.moderator).status_code,302)
        result=GatewayFinalResult.objects.get()
        self.assertEqual(result.total,80)
        self.assertTrue(result.competent)
        self.assertEqual(self.post(self.moderator).status_code,409)
        self.assertFalse(progression_eligible(self.candidate))
        with override_settings(BIH_DS201_PROGRESSION_ENABLED=True):
            self.assertTrue(progression_eligible(self.candidate))
            GatewayTheoryGrade.objects.filter(pk=self.a.pk).update(feedback="Changed source evidence")
            self.assertFalse(progression_eligible(self.candidate))
        self.client.force_login(self.candidate)
        response=self.client.get(reverse(NS),HTTP_HOST=HOST)
        self.assertContains(response,"80/100")
        self.assertNotContains(response,"Independent moderation complete")
        self.assertNotContains(response,"PRIVATE_CONTROL_SENTINEL_DS101_206")
        self.assertIn("no-store",response["Cache-Control"])
        self.assertEqual(self.client.get(self.url,HTTP_HOST=HOST).status_code,403)
    def test_access_stale_and_pending(self):
        self.assertEqual(self.post(self.reviewer).status_code,403)
        self.assertEqual(self.post(self.staff).status_code,403)
        self.assertEqual(self.post(self.candidate).status_code,403)
        self.assertEqual(self.post(self.moderator,"stale").status_code,409)
        self.e.delete()
        self.assertEqual(self.post(self.moderator).status_code,409)
        self.assertFalse(GatewayFinalResult.objects.exists())
        self.client.force_login(self.other)
        response=self.client.get(reverse(NS),HTTP_HOST=HOST)
        self.assertContains(response,"0/5")
        self.assertNotContains(response,self.candidate.username)
        with override_settings(BIH_DS101_GATEWAY_RESULTS_ENABLED=False):
            self.assertEqual(self.client.get(reverse(NS),HTTP_HOST=HOST).status_code,404)
    def test_failed_complete_record(self):
        GatewayTheoryGrade.objects.filter(pk=self.a.pk).update(total=8)
        self.assertEqual(self.post(self.moderator).status_code,302)
        self.assertFalse(GatewayFinalResult.objects.get().competent)
        with override_settings(BIH_DS201_PROGRESSION_ENABLED=True):
            self.assertFalse(progression_eligible(self.candidate))
    def test_empty_moderation_queue(self):
        self.client.force_login(self.moderator)
        GatewayTheoryAttempt.objects.all().update(version="previous")
        GatewayPracticalAttempt.objects.all().update(version="previous")
        GatewayProjectAttempt.objects.all().update(version="previous")
        response=self.client.get(reverse(NS+"_queue"),HTTP_HOST=HOST)
        self.assertContains(response,"No candidates.")
    def test_csrf(self):
        client=Client(enforce_csrf_checks=True)
        client.force_login(self.moderator)
        self.assertEqual(client.post(self.url,dict(revision=self.revision(),note="test"),HTTP_HOST=HOST).status_code,403)
