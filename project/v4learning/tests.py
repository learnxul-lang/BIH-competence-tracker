from django.test import Client
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core import signing
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from learning.public_learning import catalogue
from learning.models import FoundationPracticeAttempt, SubmissionGrade, LessonSubmission
from users.models import User_Registration_Table
from .models import PracticePack, PracticeAttempt, LabDraft, AcquisitionFlow, AcquisitionEvent
from .packs import validate_pack


@override_settings(BIH_PUBLIC_LEARNING_ENABLED=True,BIH_PUBLIC_LEARNING_PREVIEW=True,ENVIRONMENT="test",
                   BIH_V4_ANALYTICS_ENABLED=False)
class PracticeIsolationTests(TestCase):
    def setUp(self):
        self.url=reverse("v4learning:practice")
        self.item=catalogue()["lessons"][0]["id"]
        self.data={"source":"synthetic test fixture","teaching_blob":catalogue()["blob_sha"],
                   "questions":[{"id":"q1","lesson":self.item,"prompt":"2+2?","kind":"exact","answer":"4","explanation":"Add two and two."},
                                {"id":"q2","lesson":self.item,"prompt":"Explain","kind":"self-review","explanation":"Compare reasoning."}],
                   "laboratories":[{"id":"l1","lesson":self.item,"title":"Add","task":"Return a+b","starter":"def add(a,b): pass","tests":[{"name":"simple","function":"add","args":[2,2],"expected":4}]}]}
        self.rev=validate_pack(self.data)
        self.pack=PracticePack.objects.create(revision=self.rev,source="synthetic",content=self.data,approved=True)
        self.setting=override_settings(BIH_V4_PRACTICE_REVISION=self.rev)
        self.setting.enable()
        self.addCleanup(self.setting.disable)

    def user(self,name,status="approved",path="DS"):
        user=get_user_model().objects.create_user(username=name)
        User_Registration_Table.objects.create(user=user,active_status=status,study_path=path)
        return user

    def test_membership_matrix(self):
        self.assertEqual(self.client.get(self.url).status_code,302)
        for status in ["pending","suspended","rejected"]:
            self.client.force_login(self.user(status,status))
            self.assertEqual(self.client.get(self.url).status_code,403)
            self.assertEqual(self.client.post(self.url,{"action":"answer","id":"q1","answer":"4","revision":self.rev}).status_code,403)
        self.client.force_login(self.user("network",path="NET"))
        self.assertEqual(self.client.get(self.url).status_code,403)
        self.client.force_login(self.user("approved"))
        self.assertContains(self.client.get(self.url),"V4 supplementary practice")

    def test_practice_does_not_change_official_records_or_leak_answers(self):
        user=self.user("one")
        other=self.user("two")
        self.client.force_login(user)
        response=self.client.get(self.url+"?q=q1")
        self.assertNotContains(response,"Add two and two.")
        self.assertEqual(self.client.post(self.url,{"action":"answer","id":"q1","answer":"4","revision":self.rev}).status_code,302)
        self.assertEqual(PracticeAttempt.objects.get(user=user).outcome,"correct")
        self.assertContains(self.client.get(self.url+"?q=q1&review=1"),"Add two and two.")
        self.client.force_login(other)
        self.assertNotContains(self.client.get(self.url+"?q=q1&review=1"),"Add two and two.")
        self.assertEqual(FoundationPracticeAttempt.objects.count(),0)
        self.assertEqual(SubmissionGrade.objects.count(),0)
        self.assertEqual(LessonSubmission.objects.count(),0)
        self.assertEqual(self.client.post(self.url,{"action":"answer","id":"q1","answer":"4","revision":"stale"}).status_code,400)

    def test_lab_draft_isolation_and_advisory_completion(self):
        user=self.user("lab-user")
        other=self.user("lab-other")
        self.client.force_login(user)
        self.assertContains(self.client.get(self.url+"?lab=l1"),"data-python-studio")
        self.client.post(self.url,{"action":"complete","id":"l1","code":"def add(a,b): return a+b","revision":self.rev})
        self.assertTrue(LabDraft.objects.get(user=user).completed)
        self.client.force_login(other)
        self.assertNotContains(self.client.get(self.url+"?lab=l1"),"def add(a,b): return a+b")
        self.assertEqual(SubmissionGrade.objects.count(),0)

    def test_unapproved_pack_and_invalid_schema(self):
        self.client.force_login(self.user("pack-user"))
        self.pack.approved=False
        self.pack.save(update_fields=["approved"])
        self.assertEqual(self.client.get(self.url).status_code,503)
        invalid={**self.data,"teaching_blob":"bad"}
        with self.assertRaises(ValidationError):
            validate_pack(invalid)

    def test_self_review_not_auto_marked(self):
        user=self.user("review-user")
        self.client.force_login(user)
        self.client.post(self.url,{"action":"answer","id":"q2","answer":"my explanation","revision":self.rev})
        self.assertEqual(PracticeAttempt.objects.get(user=user).outcome,"reviewed")


@override_settings(BIH_PUBLIC_LEARNING_ENABLED=True,BIH_PUBLIC_LEARNING_PREVIEW=True,ENVIRONMENT="test",
                   BIH_V4_ANALYTICS_ENABLED=True)
class ConsentTests(TestCase):
    def test_no_tracking_without_consent_and_deduplicated_events(self):
        course=reverse("public_learning:guest_home")
        url=reverse("v4learning:consent")
        self.client.get(course,HTTP_REFERER="https://www.google.co.za/search?q=python")
        self.assertEqual(AcquisitionFlow.objects.count(),0)
        payload={"action":"accept","return_to":course,"lesson":"course","source":signing.dumps("google",salt="bih-v4-source")}
        self.assertEqual(self.client.post(url,payload).status_code,302)
        self.client.get(course);self.client.get(course)
        self.assertEqual(AcquisitionFlow.objects.count(),1)
        self.assertEqual(AcquisitionFlow.objects.get().source,"google")
        self.assertEqual(AcquisitionEvent.objects.filter(event="public_lesson_view").count(),1)
        self.client.post(url,{"action":"withdraw","return_to":course,"lesson":"course"})
        self.assertEqual(AcquisitionFlow.objects.count(),0)
        self.assertEqual(AcquisitionEvent.objects.count(),0)

    def test_expired_flow_not_counted_and_report_private(self):
        flow=AcquisitionFlow.objects.create(token="x"*64,source="unknown",expires_at=timezone.now()-timedelta(days=1))
        session=self.client.session;session["v4_consent"]=flow.token;session.save()
        self.client.get(reverse("public_learning:guest_home"))
        self.assertEqual(AcquisitionEvent.objects.count(),0)
        self.assertEqual(self.client.get(reverse("v4learning:analytics")).status_code,302)

    def test_consent_requires_csrf(self):
        from django.test import Client
        client=Client(enforce_csrf_checks=True)
        self.assertEqual(client.post(reverse("v4learning:consent"),{"action":"accept"}).status_code,403)


class ReviewScheduleTests(TestCase):
    def test_early_retry_does_not_advance_due_date(self):
        from .revision import review_states
        t=timezone.now()
        first={"question":"q","outcome":"correct","created_at":t}
        early={**first,"created_at":t+timedelta(hours=1)}
        late={**first,"created_at":t+timedelta(days=1)}
        self.assertEqual(review_states([first,early])["q"]["due"],t+timedelta(days=1))
        self.assertEqual(review_states([first,early,late])["q"]["due"],t+timedelta(days=4))
        incorrect={**first,"outcome":"incorrect","created_at":t+timedelta(days=2)}
        self.assertEqual(review_states([first,early,late,incorrect])["q"]["due"],incorrect["created_at"]+timedelta(minutes=10))


@override_settings(BIH_PUBLIC_LEARNING_ENABLED=True, BIH_PUBLIC_LEARNING_PREVIEW=True,
                   BIH_V4_ANALYTICS_ENABLED=True, ENVIRONMENT="test",
                   ALLOWED_HOSTS=["learn.beaconinnovationhub.co.za", "testserver"])
class PublicAnalyticsTests(TestCase):
    def test_ds101_consent_report_and_withdrawal(self):
        host = {"HTTP_HOST": "learn.beaconinnovationhub.co.za"}
        path = reverse("public_learning:ds101_lesson", args=["scientific-workflow"])
        consent = reverse("v4learning:consent")
        response = self.client.get(path, HTTP_REFERER="https://www.google.com/", **host)
        self.assertContains(response, "Allow learning analytics", count=1)
        self.assertFalse(AcquisitionFlow.objects.exists())
        payload = {"action": "accept", "return_to": path,
                   "source": response.context["guest_analytics"]["source"]}
        self.assertEqual(self.client.post(consent, payload, **host).url, path)
        self.client.get(path, **host)
        self.assertEqual(AcquisitionEvent.objects.get().lesson, "ds101:scientific-workflow")
        self.client.get(reverse("users:register"), **host)
        self.assertEqual(AcquisitionEvent.objects.filter(event="registration_started").count(), 1)
        admin = get_user_model().objects.create_superuser(username="tester", password="test-only")
        viewer = Client()
        viewer.force_login(admin)
        report = viewer.get(reverse("v4learning:analytics"), **host)
        self.assertEqual(report.context["totals"]["registration_started"], 1)
        self.assertNotContains(report, "tester")
        self.client.post(consent, {"action": "withdraw", "return_to": path}, **host)
        self.assertFalse(AcquisitionEvent.objects.exists())
