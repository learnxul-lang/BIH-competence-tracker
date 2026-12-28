from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.http import QueryDict
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from users.models import User_Registration_Table
from .cdf_gateway import VERSION
from .cdf_gateway_sections import (CRITERIA, PROJECT_FIELDS, issue_practical, issue_project,
                                   issue_defence, parse_grade, sha)
from .cdf_gateway_results import official_qualification
from .models import (CDFGatewaySectionAttempt as Attempt, CDFGatewaySectionGrade as Grade,
                     CDFGatewayTheoryAttempt, CDFGatewayTheoryGrade, LessonSubmission, SubmissionGrade)

class ContractsTests(SimpleTestCase):
    def test_pinned_variants_and_weights(self):
        issued, private = issue_practical(1, "attempt")
        self.assertEqual((issued, private), issue_practical(1, "attempt"))
        self.assertEqual(len(issued["tasks"]), 5)
        self.assertEqual(sum(x[2] for x in CRITERIA["B"]),35)
        self.assertNotEqual(issued["tasks"][0]["fixture"],private["b1"]["fixture"])
        project, control=issue_project(1,"attempt")
        self.assertEqual(sha(project["csv"]),project["digest"])
        self.assertNotEqual(project["digest"],control["digest"])
        self.assertEqual(sum(x[2] for x in CRITERIA["C"]),30)
        self.assertEqual(sum(x[2] for x in CRITERIA["D"]),15)

HOST="learn.beaconinnovationhub.co.za"
CHECKS={"eligible":True,"mastered":34,"labs_passed":34,"phases_passed":6}

@override_settings(ALLOWED_HOSTS=[HOST,"testserver"], BIH_PUBLIC_LEARNING_ENABLED=True,
                   BIH_CDF_GATEWAY_PILOT_ENABLED=True, BIH_CDF_GATEWAY_CREDIT_ENABLED=False)
class SectionTests(TestCase):
    def setUp(self):
        U=get_user_model()
        self.user=U.objects.create_user(username="cdf-sections-user")
        self.other=U.objects.create_user(username="cdf-sections-other")
        for u,path in [(self.user,"DS"),(self.other,"DE")]:
            User_Registration_Table.objects.create(user=u,study_path=path,active_status="approved")
        self.reviewer=U.objects.create_superuser(username="cdf-sections-reviewer",password="test")
        self.unassigned=U.objects.create_superuser(username="cdf-sections-unassigned",password="test")
        self.client.force_login(self.user)
        for target in ["learning.cdf_gateway_views.eligibility","learning.cdf_gateway_section_views.eligibility"]:
            p=patch(target,return_value=CHECKS.copy());p.start();self.addCleanup(p.stop)

    def get(self,name,*args):
        return self.client.get(reverse("learning:cdf_section_"+name,args=args),HTTP_HOST=HOST)

    def post(self,name,data,*args):
        return self.client.post(reverse("learning:cdf_section_"+name,args=args),data,HTTP_HOST=HOST)

    def start(self,section):
        self.assertEqual(self.get("entry",section).status_code,200)
        self.assertEqual(self.post("entry",{"action":"start"},section).status_code,302)
        return Attempt.objects.get(user=self.user,section=section)

    def code(self,row,action="submit",revision=0):
        return {"action":action,"revision":str(revision),**{q["key"]+"_"+k:"sample "+k
                for q in row.issued["tasks"] for k in ("code","explanation","evidence")}}

    def grade(self,section):
        return {"action":"grade","feedback":"Independently reviewed",
                "repository_verified":"yes","independent_verified":"yes",
                **{key:str(maximum) for key,_,maximum in CRITERIA[section]},
                **{key+"_verification":"Independent evidence" for key,_,_ in CRITERIA[section]}}

    def project_payload(self,row):
        return {"action":"submit","revision":"0",**{key:"Evidence" for key in PROJECT_FIELDS},
                "repository":"https://github.com/example/project/commit/"+"a"*40,"digest":row.issued["digest"]}

    def test_b_timer_privacy_and_grade(self):
        row=self.start("B")
        self.assertEqual(row.deadline-row.started_at,timedelta(minutes=120))
        self.assertEqual(self.post("entry",{"action":"start"},"B").status_code,302)
        self.assertEqual(Attempt.objects.count(),1)
        page=self.get("attempt",row.pk)
        self.assertContains(page,"Python Studio")
        self.assertNotContains(page,"novel_expected")
        self.assertEqual(self.post("attempt",self.code(row,"save"),row.pk).status_code,302)
        self.assertEqual(self.post("attempt",self.code(row,"save"),row.pk).status_code,409)
        self.client.force_login(self.other)
        self.assertEqual(self.get("attempt",row.pk).status_code,404)
        self.client.force_login(self.reviewer)
        self.assertEqual(self.get("review",row.pk).status_code,403)
        self.client.force_login(self.user)
        self.assertEqual(self.post("attempt",self.code(row,revision=1),row.pk).status_code,302)
        self.assertEqual(self.post("attempt",self.code(row,revision=2),row.pk).status_code,409)
        self.client.force_login(self.reviewer)
        self.assertContains(self.get("review",row.pk),"novel_expected")
        self.assertEqual(self.post("review",self.grade("B")|{"b1":"8"},row.pk).status_code,400)
        self.assertEqual(self.post("review",self.grade("B")|{"independent_verified":"no"},row.pk).status_code,400)
        self.assertEqual(self.post("review",self.grade("B"),row.pk).status_code,302)
        self.assertEqual(Grade.objects.get(attempt=row).total,35)
        self.assertEqual(self.post("review",self.grade("B"),row.pk).status_code,409)
        self.assertFalse(LessonSubmission.objects.exists())
        self.assertFalse(SubmissionGrade.objects.exists())

    def test_c_download_project_and_d_supervision(self):
        c=self.start("C")
        self.assertEqual(c.deadline-c.started_at,timedelta(days=7))
        response=self.get("download",c.pk)
        self.assertEqual(response.content,c.issued["csv"].encode())
        self.assertEqual(sha(response.content.decode()),c.issued["digest"])
        self.client.force_login(self.other)
        self.assertEqual(self.get("download",c.pk).status_code,404)
        self.client.force_login(self.user)
        self.assertEqual(self.post("attempt",self.project_payload(c)|{"digest":"wrong"},c.pk).status_code,400)
        self.assertEqual(self.post("attempt",self.project_payload(c),c.pk).status_code,302)
        self.assertEqual(self.post("entry",{"action":"start"},"D").status_code,400)
        self.client.force_login(self.reviewer)
        self.assertEqual(self.post("review",self.grade("C"),c.pk).status_code,302)
        scheduled=(timezone.now()+timedelta(minutes=5)).replace(tzinfo=None).isoformat(timespec="minutes")
        self.assertEqual(self.post("schedule",{"project":str(c.pk),"scheduled":scheduled}).status_code,302)
        d=Attempt.objects.get(section="D")
        self.assertEqual(d.supervisor_id,self.reviewer.pk)
        self.assertEqual(self.post("review",{"action":"start"},d.pk).status_code,409)
        d.scheduled_at=timezone.now()-timedelta(minutes=1);d.save(update_fields=["scheduled_at"])
        self.client.force_login(self.unassigned)
        self.assertEqual(self.get("review",d.pk).status_code,403)
        self.client.force_login(self.reviewer)
        self.assertEqual(self.post("review",{"action":"start"},d.pk).status_code,302)
        d.refresh_from_db()
        self.assertEqual(d.deadline-d.started_at,timedelta(minutes=30))
        self.client.force_login(self.user)
        self.assertNotContains(self.get("attempt",d.pk),d.issued["tasks"][0]["prompt"])
        self.assertEqual(self.post("attempt",self.code(d),d.pk).status_code,400)
        self.client.force_login(self.reviewer)
        self.assertEqual(self.post("review",{"action":"release","oral_evidence":"Observed oral reasoning"},d.pk).status_code,302)
        self.client.force_login(self.user)
        self.assertContains(self.get("attempt",d.pk),d.issued["tasks"][0]["prompt"])
        self.assertEqual(self.post("attempt",self.code(d),d.pk).status_code,302)
        self.client.force_login(self.reviewer)
        self.assertEqual(self.post("review",self.grade("D"),d.pk).status_code,302)
        self.assertEqual(Grade.objects.get(attempt=d).total,15)

    def test_expiry_csrf_and_default_off(self):
        with override_settings(BIH_CDF_GATEWAY_PILOT_ENABLED=False):
            self.assertEqual(self.get("entry","B").status_code,404)
        secure=Client(enforce_csrf_checks=True);secure.force_login(self.user)
        self.assertEqual(secure.post(reverse("learning:cdf_section_entry",args=["B"]),{"action":"start"},HTTP_HOST=HOST).status_code,403)
        row=self.start("B")
        row.started_at=timezone.now()-timedelta(hours=3)
        row.deadline=timezone.now()-timedelta(hours=1)
        row.save(update_fields=["started_at","deadline"])
        self.assertEqual(self.post("attempt",self.code(row),row.pk).status_code,302)
        row.refresh_from_db()
        self.assertEqual(row.status,"expired")
        self.assertEqual(row.answers,{})

    def test_stored_results_only(self):
        now=timezone.now()
        a=CDFGatewayTheoryAttempt.objects.create(user=self.user,version=VERSION,questions=[],reviewer_rubric=[],
            started_at=now-timedelta(minutes=10),deadline=now+timedelta(minutes=35),submitted_at=now,status="submitted")
        CDFGatewayTheoryGrade.objects.create(attempt=a,reviewer=self.reviewer,marks={},total=20,feedback="Verified")
        for section,total in [("B",35),("C",30),("D",15)]:
            extra={"supervisor":self.reviewer,"scheduled_at":now} if section=="D" else {}
            row=Attempt.objects.create(user=self.user,version=VERSION,section=section,started_at=now-timedelta(minutes=5),
                deadline=now+timedelta(minutes=25),submitted_at=now,status="submitted",**extra)
            if section!="D":
                Grade.objects.create(attempt=row,reviewer=self.reviewer,marks={},verification={},total=total,feedback="Verified")
        self.assertFalse(official_qualification(self.user,CHECKS)["passed"])
        d=Attempt.objects.get(section="D")
        Grade.objects.create(attempt=d,reviewer=self.reviewer,marks={},verification={},total=15,feedback="Verified")
        self.assertTrue(official_qualification(self.user,CHECKS)["passed"])
        self.assertFalse(official_qualification(self.user,CHECKS|{"eligible":False})["passed"])
        self.assertFalse(official_qualification(self.other,CHECKS)["passed"])
