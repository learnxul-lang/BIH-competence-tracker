from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase, SimpleTestCase, Client, override_settings
from django.urls import reverse
from django.utils import timezone
from users.models import RoleGrant, User_Registration_Table
from .models import (GatewayProjectAttempt, GatewayProjectGrade, GatewaySupervisedSession,
                     GatewayDefenceGrade, GatewayLiveCodingGrade, LessonSubmission, SubmissionGrade)
from .ds101_gateway_project import VERSION as PROJECT_VERSION, rubric_snapshot
from .ds101_gateway_supervised import SCENARIOS, issue_challenge, defence_snapshot, coding_rubric

HOST="learn.beaconinnovationhub.co.za"
NS="public_learning:ds101_gateway_supervised"

class SupervisedContract(SimpleTestCase):
    def test_fixtures_and_rubrics(self):
        self.assertEqual(sum(q["maximum"] for q in defence_snapshot()),15)
        self.assertEqual(sum(q["maximum"] for q in coding_rubric()),10)
        for scenario in SCENARIOS:
            with self.subTest(scenario=scenario):
                challenge,control=issue_challenge("fixed",scenario)
                self.assertEqual((challenge,control),issue_challenge("fixed",scenario))
                self.assertNotIn("novel_control",challenge)
                self.assertNotIn("issued_control",challenge)
                if challenge["language"]=="python":
                    compile(challenge["fixture"],"<fixture>","exec")
                    compile(control["novel_fixture"],"<fixture>","exec")
                else:
                    import sqlite3
                    with sqlite3.connect(":memory:") as db:
                        db.executescript(challenge["fixture"])
                        self.assertEqual(db.execute("SELECT COUNT(*) FROM deliveries").fetchone()[0],5)
                        self.assertEqual(len(control["issued_control"]),3)

@override_settings(ALLOWED_HOSTS=[HOST,"testserver"],BIH_PUBLIC_LEARNING_ENABLED=True,BIH_DS101_GATEWAY_SUPERVISED_ENABLED=True)
class SupervisedTests(TestCase):
    def setUp(self):
        self.user=self.participant("oral-candidate")
        self.other=self.participant("oral-other")
        self.assessor=self.participant("oral-assessor")
        self.unassigned=self.participant("oral-unassigned")
        for u in (self.assessor,self.unassigned):
            RoleGrant.objects.create(user=u,role=RoleGrant.Role.ASSESSOR)
        self.admin=get_user_model().objects.create_superuser(username="oral-admin")
        self.staff=get_user_model().objects.create_user(username="oral-staff",is_staff=True)
        self.project=GatewayProjectAttempt.objects.create(user=self.user,version=PROJECT_VERSION,rubric=rubric_snapshot(),
            answers={"commit_url":"https://github.com/synthetic/project/commit/"+"a"*40,"evidence":{"c2":"SQL reconciliation"}},
            started_at=timezone.now()-timedelta(days=2),deadline=timezone.now()+timedelta(days=5),
            submitted_at=timezone.now()-timedelta(days=1),status="submitted")
        self.grade=GatewayProjectGrade.objects.create(attempt=self.project,reviewer=self.assessor,marks={},verification={},total=32,
            repository_verified=True,feedback="Verified project")
        self.f=patch("learning.ds101_gateway_supervised_views.participant_foundation",return_value={"passed":True})
        self.m=patch("learning.ds101_gateway_supervised_views.module_verified",return_value=True)
        self.foundation=self.f.start();self.modules=self.m.start()
        self.addCleanup(self.f.stop);self.addCleanup(self.m.stop)
    def participant(self,name):
        u=get_user_model().objects.create_user(username=name)
        User_Registration_Table.objects.create(user=u,study_path="DS",active_status="approved")
        return u
    def login(self,u):self.client.force_login(u)
    def get(self,url):return self.client.get(url,HTTP_HOST=HOST)
    def post(self,url,data):return self.client.post(url,data,HTTP_HOST=HOST)
    def schedule_data(self):
        return dict(project_id=str(self.project.pk),assessor_id=str(self.assessor.pk),
                    scheduled_at=(timezone.now()+timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M"),
                    meeting_url="https://meet.google.com/abc-defg-hij",scenario="demand")
    def assigned(self):
        self.login(self.admin)
        self.assertEqual(self.post(reverse(NS+"_schedule"),self.schedule_data()).status_code,302)
        return GatewaySupervisedSession.objects.get(project=self.project)
    def marks(self,rubric,action):
        return dict(action=action,feedback="Verified independently",**{q["key"]+"_mark":str(q["maximum"]) for q in rubric},
                    **{q["key"]+"_verification":"Observed independent evidence" for q in rubric})
    def test_gates_scheduling_and_csrf(self):
        url=reverse(NS+"_schedule")
        self.login(self.admin)
        with override_settings(BIH_DS101_GATEWAY_SUPERVISED_ENABLED=False):
            self.assertEqual(self.get(url).status_code,404)
        self.assertEqual(self.client.get(url,HTTP_HOST="testserver").status_code,404)
        self.login(self.staff);self.assertEqual(self.post(url,self.schedule_data()).status_code,403)
        self.login(self.admin)
        self.assertEqual(self.post(url,self.schedule_data()|{"assessor_id":str(self.user.pk)}).status_code,403)
        RoleGrant.objects.create(user=self.user,role=RoleGrant.Role.ADMINISTRATOR)
        self.login(self.user)
        self.assertEqual(self.post(url,self.schedule_data()).status_code,403)
        self.login(self.admin)
        self.assertEqual(self.post(url,self.schedule_data()|{"meeting_url":"https://evil.invalid"}).status_code,400)
        self.grade.total=23;self.grade.save(update_fields=["total"])
        self.assertEqual(self.post(url,self.schedule_data()).status_code,403)
        self.grade.total=32;self.grade.save(update_fields=["total"])
        self.foundation.return_value={"passed":False}
        self.assertEqual(self.post(url,self.schedule_data()).status_code,403)
        self.foundation.return_value={"passed":True}
        secure=Client(enforce_csrf_checks=True);secure.force_login(self.admin)
        self.assertEqual(secure.post(url,self.schedule_data(),HTTP_HOST=HOST).status_code,403)
        self.assertFalse(GatewaySupervisedSession.objects.exists())
    def test_overlapping_assignment_and_prestart_reschedule(self):
        row=self.assigned()
        self.assertEqual(self.post(reverse(NS+"_schedule"),self.schedule_data()|{"scenario":"expiry"}).status_code,302)
        row.refresh_from_db()
        self.assertEqual(len(row.schedule_history),2)
        self.assertEqual(row.challenge["title"],SCENARIOS["expiry"])
        other=GatewayProjectAttempt.objects.create(user=self.other,version=PROJECT_VERSION,rubric=rubric_snapshot(),
            started_at=timezone.now()-timedelta(days=2),deadline=timezone.now()+timedelta(days=5),
            submitted_at=timezone.now()-timedelta(days=1),status="submitted")
        GatewayProjectGrade.objects.create(attempt=other,reviewer=self.assessor,marks={},verification={},total=30,
            repository_verified=True,feedback="Verified")
        self.assertEqual(self.post(reverse(NS+"_schedule"),self.schedule_data()|{"project_id":str(other.pk)}).status_code,409)
        self.assertEqual(GatewaySupervisedSession.objects.count(),1)

    def test_full_assigned_workflow(self):
        row=self.assigned()
        assessor=reverse(NS+"_assessor",args=[row.pk]);candidate=reverse(NS+"_candidate",args=[row.pk])
        self.login(self.other);self.assertEqual(self.get(candidate).status_code,404)
        self.login(self.unassigned);self.assertEqual(self.get(assessor).status_code,404)
        self.login(self.user)
        self.assertNotContains(self.get(candidate),row.challenge["prompt"])
        self.assertNotContains(self.get(candidate),row.defence_questions[0]["prompt"])
        self.assertEqual(self.post(candidate,{"action":"submit"}).status_code,409)
        self.login(self.assessor)
        self.assertEqual(self.post(assessor,{"action":"start_coding"}).status_code,409)
        self.assertEqual(self.post(assessor,{"action":"start_defence"}).status_code,409)
        questions={q["key"]+"_prompt":"Project-specific question "+q["key"] for q in row.defence_questions}
        self.assertEqual(self.post(assessor,questions|{"action":"questions"}).status_code,302)
        row.scheduled_at=timezone.now()-timedelta(seconds=1)
        row.save(update_fields=["scheduled_at"])
        self.assertEqual(self.post(assessor,{"action":"start_defence"}).status_code,302)
        row.refresh_from_db();self.assertEqual(row.defence_deadline-row.defence_started_at,timedelta(minutes=20))
        self.login(self.user);self.assertNotContains(self.get(candidate),"Project-specific question")
        self.login(self.admin);self.assertEqual(self.post(reverse(NS+"_schedule"),self.schedule_data()).status_code,409)
        self.login(self.assessor)
        self.assertEqual(self.post(assessor,self.marks(row.defence_questions,"finish_defence")|{"d1_mark":"4"}).status_code,400)
        self.assertEqual(self.post(assessor,self.marks(row.defence_questions,"finish_defence")).status_code,302)
        self.assertEqual(GatewayDefenceGrade.objects.get(session=row).total,15)
        self.assertEqual(self.post(assessor,self.marks(row.defence_questions,"finish_defence")).status_code,409)
        self.assertEqual(self.post(assessor,{"action":"start_coding"}).status_code,302)
        row.refresh_from_db();self.assertEqual(row.coding_deadline-row.coding_started_at,timedelta(minutes=30))
        self.assertEqual(self.post(assessor,self.marks(coding_rubric(),"grade_coding")).status_code,409)
        self.login(self.user);page=self.get(candidate)
        self.assertContains(page,row.challenge["title"])
        self.assertContains(page,"data-python-fixture=")
        self.assertNotContains(page,"Private novel input")
        self.assertNotContains(page,"novel_control")
        self.assertIn("no-store",page["Cache-Control"])
        self.assertIn("noindex",page["X-Robots-Tag"])
        answers=dict(action="save",revision="0",code="<script>bad</script>",explanation="Reason",evidence="Output")
        self.assertEqual(self.post(candidate,answers).status_code,302)
        self.assertContains(self.get(candidate),"&lt;script&gt;bad&lt;/script&gt;")
        self.assertEqual(self.post(candidate,answers).status_code,409)
        self.assertEqual(self.post(candidate,answers|{"revision":"1","action":"submit","code":"print(n)"}).status_code,302)
        self.assertEqual(self.post(candidate,answers|{"revision":"2"}).status_code,409)
        self.login(self.assessor);self.assertContains(self.get(assessor),"Private novel input")
        self.assertEqual(self.post(assessor,self.marks(coding_rubric(),"grade_coding")|{"e2_mark":"5"}).status_code,400)
        self.assertEqual(self.post(assessor,self.marks(coding_rubric(),"grade_coding")).status_code,302)
        self.assertEqual(GatewayLiveCodingGrade.objects.get(session=row).total,10)
        self.assertEqual(self.post(assessor,self.marks(coding_rubric(),"grade_coding")).status_code,409)
        self.login(self.user);self.assertContains(self.get(candidate),"Official live coding result: 10/10")
        self.assertNotContains(self.get(candidate),"Observed independent evidence")
        self.assertFalse(LessonSubmission.objects.exists());self.assertFalse(SubmissionGrade.objects.exists())
    def test_expiry_and_assessor_revocation(self):
        row=self.assigned()
        row.phase="coding";row.coding_started_at=timezone.now()-timedelta(minutes=30)
        row.coding_deadline=timezone.now();row.coding_answers={"code":"saved","explanation":"","evidence":""}
        row.save()
        candidate=reverse(NS+"_candidate",args=[row.pk]);assessor=reverse(NS+"_assessor",args=[row.pk])
        self.login(self.user)
        self.assertEqual(self.post(candidate,dict(action="submit",revision="0",code="late",explanation="",evidence="")).status_code,302)
        row.refresh_from_db();self.assertEqual(row.phase,"coding_done");self.assertEqual(row.coding_answers["code"],"saved")
        self.assertEqual(row.coding_submitted_at,row.coding_deadline)
        RoleGrant.objects.filter(user=self.assessor,role=RoleGrant.Role.ASSESSOR).delete()
        self.login(self.assessor);self.assertEqual(self.get(assessor).status_code,403)
