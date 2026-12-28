from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from users.models import User_Registration_Table
from .cdf_gateway import eligibility
from .cdf_gateway_results import official_qualification
from .cdf_pilot_health import database_readiness
from .foundation_v3 import units, activity_key, LESSON_KEY, REVISION, VERSION
from .models import FoundationPracticeAttempt, LessonSubmission, SubmissionGrade

HOST="learn.beaconinnovationhub.co.za"

@override_settings(ALLOWED_HOSTS=[HOST,"testserver"], BIH_PUBLIC_LEARNING_ENABLED=True,
    BIH_CDF_GATEWAY_PILOT_ENABLED=True, BIH_CDF_GATEWAY_COHORT_REQUIRED=True,
    BIH_CDF_GATEWAY_CREDIT_ENABLED=False)
class ControlledPilotTests(TestCase):
    def setUp(self):
        U=get_user_model()
        self.candidate=U.objects.create_user(username="cdf-pilot-candidate")
        self.other=U.objects.create_user(username="cdf-pilot-not-enrolled")
        self.reviewer=U.objects.create_superuser(username="cdf-pilot-admin",password="synthetic-only")
        for u in (self.candidate,self.other):
            User_Registration_Table.objects.create(user=u,study_path="DS",active_status="approved")

    def get(self,name,*args):
        return self.client.get(reverse("learning:"+name,args=args),HTTP_HOST=HOST)

    def post(self,name,data,*args):
        return self.client.post(reverse("learning:"+name,args=args),data,HTTP_HOST=HOST)

    def seed(self):
        for unit in units():
            if unit["kind"]=="capstone":
                continue
            if unit["kind"]=="lab":
                total=len(unit["questions"])
                FoundationPracticeAttempt.objects.create(user=self.candidate,version=VERSION,unit=unit["key"],correct=total,total=total)
            submission=LessonSubmission.objects.create(user=self.candidate,lesson_key=LESSON_KEY,revision=REVISION,
                activity_key=activity_key(unit["key"],1),activity_title=unit["title"],lesson_title="Common Data Foundations",
                status="submitted",answer="Synthetic fixture",submitted_at=timezone.now())
            SubmissionGrade.objects.create(submission=submission,grader=self.reviewer,practical=45,defence=20,
                documentation=7,feedback="Synthetic independent grade")

    def test_cohort_and_actual_prerequisites(self):
        self.client.force_login(self.candidate)
        with override_settings(BIH_CDF_GATEWAY_COHORT_IDS=""):
            self.assertEqual(self.get("cdf_gateway_dashboard").status_code,403)
        with override_settings(BIH_CDF_GATEWAY_COHORT_IDS=str(self.candidate.pk)):
            self.assertEqual(self.get("cdf_gateway_dashboard").status_code,200)
            self.assertEqual(self.post("cdf_gateway_theory",{"action":"start"}).status_code,403)
            self.seed()
            self.assertTrue(eligibility(self.candidate)["eligible"])
            self.assertFalse(official_qualification(self.candidate)["passed"])
            self.assertEqual(self.post("cdf_gateway_theory",{"action":"start"}).status_code,302)
            self.client.force_login(self.other)
            self.assertEqual(self.get("cdf_gateway_dashboard").status_code,403)
            self.assertEqual(self.post("cdf_section_entry",{"action":"start"},"B").status_code,403)

    def test_production_cannot_disable_cohort_requirement(self):
        from .cdf_pilot import cohort_required
        with override_settings(ENVIRONMENT="production", BIH_CDF_GATEWAY_COHORT_REQUIRED=False):
            self.assertTrue(cohort_required())

    def test_malformed_allowlist_denies_access(self):
        self.client.force_login(self.candidate)
        with override_settings(BIH_CDF_GATEWAY_COHORT_IDS=f"{self.candidate.pk},invalid"):
            self.assertEqual(self.get("cdf_gateway_dashboard").status_code,403)

    def test_readiness_restricted_and_read_only(self):
        self.assertTrue(database_readiness()["ready"])
        self.assertEqual(self.get("cdf_gateway_readiness").status_code,403)
        self.client.force_login(self.candidate)
        self.assertEqual(self.get("cdf_gateway_readiness").status_code,403)
        self.client.force_login(self.reviewer)
        response=self.get("cdf_gateway_readiness")
        self.assertEqual(response.status_code,200)
        self.assertTrue(response.json()["ready"])
        self.assertNotIn("database_url",response.json())
        self.assertEqual(LessonSubmission.objects.count(),0)
