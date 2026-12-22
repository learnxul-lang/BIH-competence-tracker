from datetime import timedelta
from hashlib import sha256
from io import BytesIO
import json
from unittest.mock import patch
from zipfile import ZipFile

from django.contrib.auth import get_user_model
from django.test import Client, TestCase, SimpleTestCase, override_settings
from django.urls import reverse
from users.models import RoleGrant, User_Registration_Table
from .models import GatewayProjectAttempt, GatewayProjectDataset, GatewayProjectGrade, GatewayTheoryGrade, GatewayPracticalGrade, LessonSubmission, SubmissionGrade
from .ds101_gateway_project import rubric_snapshot, commit_url

HOST="learn.beaconinnovationhub.co.za"
NS="public_learning:ds101_gateway_project"
SECRET="ci-project-fixture-secret-not-for-production-0001"
COMMIT="https://github.com/synthetic/mnandi-project/commit/"+"a"*40

class ProjectContract(SimpleTestCase):
    def test_rubric_and_commit_url(self):
        self.assertEqual([q["maximum"] for q in rubric_snapshot()],[5,8,5,6,6,6,4])
        self.assertEqual(sum(q["maximum"] for q in rubric_snapshot()),40)
        self.assertEqual(commit_url(COMMIT.upper().replace("HTTPS://GITHUB.COM/","https://github.com/")),COMMIT.replace("synthetic/mnandi-project","SYNTHETIC/MNANDI-PROJECT"))
        for url in ("https://github.com/a/b","https://github.com/a/b/tree/main",
                    "https://github.com.evil.invalid/a/b/commit/"+"a"*40,
                    "https://github.com/a/b/commit/abc123",
                    "https://github.com/a/../commit/"+"a"*40,
                    COMMIT+"?x=1", COMMIT+"#x", COMMIT+"/", "javascript:alert(1)"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                commit_url(url)

@override_settings(ALLOWED_HOSTS=[HOST,"testserver"],BIH_PUBLIC_LEARNING_ENABLED=True,
                   BIH_DS101_GATEWAY_PROJECT_ENABLED=True,BIH_DS101_PROJECT_DATASET_SECRET=SECRET)
class GatewayProjectTests(TestCase):
    def setUp(self):
        self.user=self.participant("project-candidate")
        self.other=self.participant("project-other")
        self.assessor=self.participant("project-assessor")
        self.cross=self.participant("project-other-field","DE")
        RoleGrant.objects.create(user=self.assessor,role=RoleGrant.Role.ASSESSOR)
        RoleGrant.objects.create(user=self.cross,role=RoleGrant.Role.ASSESSOR)
        self.staff=get_user_model().objects.create_user(username="project-staff",is_staff=True)
        self.client.force_login(self.user)
        self.foundation=patch("learning.ds101_gateway_project_views.participant_foundation",return_value={"passed":True})
        self.modules=patch("learning.ds101_gateway_project_views.module_verified",return_value=True)
        self.f=self.foundation.start();self.m=self.modules.start()
        self.addCleanup(self.foundation.stop);self.addCleanup(self.modules.stop)

    def participant(self,name,path="DS"):
        user=get_user_model().objects.create_user(username=name)
        User_Registration_Table.objects.create(user=user,study_path=path,active_status="approved")
        return user

    def get(self,url):
        return self.client.get(url,HTTP_HOST=HOST)

    def post(self,url,values):
        return self.client.post(url,values,HTTP_HOST=HOST)

    def start(self):
        self.assertEqual(self.post(reverse(NS),{"action":"start"}).status_code,302)
        return GatewayProjectAttempt.objects.get(user=self.user)

    def submission(self,row,revision=0,action="save"):
        return dict(action=action,revision=str(revision),commit_url=COMMIT,
                    dataset_sha256=row.dataset.archive_sha256,run_instructions="Run isolated tests and notebook.",
                    provenance="Issued synthetic manifest; experiment seed 42; transformation audit.",
                    attestation="yes",**{q["key"]:"Evidence in report/findings.md" for q in row.rubric})

    def marks(self,row):
        return dict(repository_check="verified",feedback="Independent review completed.",
                    **{q["key"]+"_mark":str(q["maximum"]) for q in row.rubric},
                    **{q["key"]+"_verification":"Independently reproduced issued and novel inputs." for q in row.rubric})

    def test_gates_configuration_csrf_and_no_implicit_issuance(self):
        url=reverse(NS)
        with override_settings(BIH_DS101_GATEWAY_PROJECT_ENABLED=False):
            self.assertEqual(self.get(url).status_code,404)
            self.assertEqual(self.post(url,{"action":"start"}).status_code,404)
        self.assertEqual(self.client.get(url,HTTP_HOST="testserver").status_code,404)
        self.client.logout()
        self.assertEqual(self.get(url).status_code,403)
        self.client.force_login(self.user)
        self.assertEqual(self.get(url).status_code,200)
        self.assertFalse(GatewayProjectAttempt.objects.exists())
        self.f.return_value={"passed":False}
        self.assertEqual(self.post(url,{"action":"start"}).status_code,403)
        self.f.return_value={"passed":True}
        self.m.side_effect=lambda u,m:m!=6
        self.assertEqual(self.post(url,{"action":"start"}).status_code,403)
        self.m.side_effect=None
        with override_settings(BIH_DS101_PROJECT_DATASET_SECRET=""):
            self.assertEqual(self.post(url,{"action":"start"}).status_code,503)
        secure=Client(enforce_csrf_checks=True)
        secure.force_login(self.user)
        self.assertEqual(secure.post(url,{"action":"start"},HTTP_HOST=HOST).status_code,403)
        page=secure.get(url,HTTP_HOST=HOST,secure=True)
        self.assertEqual(page["Referrer-Policy"],"same-origin")
        token=secure.cookies["csrftoken"].value
        self.assertEqual(secure.post(url,{"action":"start","csrfmiddlewaretoken":token},HTTP_HOST=HOST,secure=True,HTTP_ORIGIN="null").status_code,403)
        self.assertFalse(GatewayProjectAttempt.objects.exists())
        self.assertFalse(GatewayProjectDataset.objects.exists())

    def test_full_project_workflow_and_private_review(self):
        row=self.start()
        self.assertEqual(row.deadline-row.started_at,timedelta(days=7))
        self.assertEqual(self.start().pk,row.pk)
        self.assertEqual(GatewayProjectDataset.objects.count(),1)
        data=row.dataset
        self.assertNotEqual(data.archive_sha256,data.novel_sha256)
        url=reverse(NS+"_attempt",args=[row.pk])
        download=reverse(NS+"_download",args=[row.pk])
        review=reverse(NS+"_review",args=[row.pk])
        novel=reverse(NS+"_review_download",args=[row.pk,"novel"])
        issued=reverse(NS+"_review_download",args=[row.pk,"issued"])
        page=self.get(url)
        self.assertContains(page,data.archive_sha256)
        self.assertNotContains(page,data.novel_sha256)
        self.assertNotContains(page,"monthly_cents")
        self.assertNotContains(page,"clean_counts")
        self.assertNotContains(page,SECRET)
        self.assertIn("no-store",page["Cache-Control"])
        self.assertIn("noindex",page["X-Robots-Tag"])
        response=self.get(download)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response["Content-Type"],"application/zip")
        self.assertIn("attachment",response["Content-Disposition"])
        self.assertIn("no-store",response["Cache-Control"])
        self.assertEqual(sha256(response.content).hexdigest(),data.archive_sha256)
        with ZipFile(BytesIO(response.content)) as z:
            manifest=json.loads(z.read("manifest.json"))
            self.assertEqual(len(manifest["files"]),10)
            self.assertEqual(len(z.namelist()),11)
            self.assertNotIn("monthly_cents",manifest)
            self.assertNotIn("seed",manifest)
        with override_settings(BIH_DS101_PROJECT_DATASET_SECRET=""):
            self.assertEqual(self.start().pk,row.pk)
            self.assertEqual(self.get(download).content,response.content)
        self.client.force_login(self.other)
        self.assertEqual(self.get(url).status_code,404)
        self.assertEqual(self.get(download).status_code,404)
        self.assertEqual(self.post(url,self.submission(row)).status_code,404)
        self.assertEqual(self.get(novel).status_code,403)
        self.client.force_login(self.assessor)
        self.assertEqual(self.get(review).status_code,403)
        self.assertEqual(self.get(novel).status_code,403)
        self.client.force_login(self.user)
        self.assertEqual(self.post(url,self.submission(row)|{"dataset_sha256":"0"*64}).status_code,400)
        self.assertEqual(self.post(url,self.submission(row)|{"commit_url":"https://github.com/a/b/tree/main"}).status_code,400)
        self.assertEqual(self.post(url,self.submission(row,action="submit")|{"c7":""}).status_code,400)
        self.assertEqual(self.post(url,self.submission(row)|{"c1":"<script>bad</script>"}).status_code,302)
        self.assertContains(self.get(url),"&lt;script&gt;bad&lt;/script&gt;")
        self.assertEqual(self.post(url,self.submission(row)).status_code,409)
        self.assertEqual(self.post(url,self.submission(row,revision=1,action="submit")).status_code,302)
        row.refresh_from_db()
        self.assertEqual(row.status,"submitted")
        self.assertEqual(row.answers["commit_url"],COMMIT)
        self.assertEqual(self.post(url,self.submission(row,revision=2)).status_code,409)
        self.client.force_login(self.staff)
        self.assertEqual(self.get(review).status_code,403)
        self.client.force_login(self.cross)
        self.assertEqual(self.get(novel).status_code,403)
        self.client.force_login(self.assessor)
        self.assertContains(self.get(review),"Private novel reconciliation controls")
        self.assertEqual(self.get(issued).content,response.content)
        self.assertEqual(sha256(self.get(novel).content).hexdigest(),data.novel_sha256)
        self.assertEqual(self.post(review,self.marks(row)|{"c2_mark":"9"}).status_code,400)
        self.assertEqual(self.post(review,self.marks(row)|{"c1_verification":""}).status_code,400)
        self.assertEqual(self.post(review,self.marks(row)|{"repository_check":"unverified"}).status_code,400)
        self.assertFalse(GatewayProjectGrade.objects.exists())
        self.assertEqual(self.post(review,self.marks(row)).status_code,302)
        grade=GatewayProjectGrade.objects.get(attempt=row)
        self.assertEqual(grade.total,40)
        self.assertTrue(grade.repository_verified)
        self.assertEqual(self.post(review,self.marks(row)).status_code,409)
        self.client.force_login(self.user)
        self.assertContains(self.get(url),"Verified project result: 40/40")
        self.assertNotContains(self.get(url),data.novel_sha256)
        self.assertNotContains(self.get(url),"Independently reproduced issued and novel inputs.")
        RoleGrant.objects.create(user=self.user,role=RoleGrant.Role.ASSESSOR)
        self.assertEqual(self.get(review).status_code,404)
        self.assertFalse(GatewayTheoryGrade.objects.exists())
        self.assertFalse(GatewayPracticalGrade.objects.exists())
        self.assertFalse(LessonSubmission.objects.exists())
        self.assertFalse(SubmissionGrade.objects.exists())

    def test_deadline_integrity_and_distinct_attempts(self):
        row=self.start()
        url=reverse(NS+"_attempt",args=[row.pk])
        download=reverse(NS+"_download",args=[row.pk])
        self.assertEqual(self.post(url,self.submission(row)|{"c1":"Saved before deadline"}).status_code,302)
        with patch("learning.ds101_gateway_project_views.now",return_value=row.deadline):
            self.assertContains(self.get(url),"Project window ended")
            self.assertEqual(self.post(url,self.submission(row,revision=1,action="submit")|{"c1":"Late replacement"}).status_code,302)
        row.refresh_from_db()
        self.assertEqual(row.status,"expired")
        self.assertEqual(row.submitted_at,row.deadline)
        self.assertEqual(row.answers["evidence"]["c1"],"Saved before deadline")
        GatewayProjectDataset.objects.filter(attempt=row).update(learner_archive=b"corrupted")
        self.assertEqual(self.get(download).status_code,503)
        self.client.force_login(self.other)
        self.assertEqual(self.post(reverse(NS),{"action":"start"}).status_code,302)
        other=GatewayProjectAttempt.objects.get(user=self.other)
        self.assertNotEqual(other.dataset.archive_sha256,row.dataset.archive_sha256)
