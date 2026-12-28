from datetime import timedelta
from unittest.mock import patch
import sqlite3
from django.contrib.auth import get_user_model
from django.test import TestCase, Client, override_settings, SimpleTestCase
from django.urls import reverse
from users.models import RoleGrant, User_Registration_Table
from .models import GatewayPracticalAttempt, GatewayPracticalGrade, LessonSubmission, SubmissionGrade
from .ds101_gateway_practical import issue_tasks, TASKS, DIMENSIONS

HOST="learn.beaconinnovationhub.co.za"
NS="public_learning:ds101_gateway_practical"

class PracticalFixtures(SimpleTestCase):
    def test_pca_controls_against_numpy_when_available(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("NumPy installed in DS101 release-quality CI")
        import ast
        q,r=issue_tasks(1,"pca-check")
        for fixture,control in ((q[2]["fixture"],r[2]["issued_control"]),(r[2]["fixture"],r[2]["novel_control"])):
            matrix=np.asarray(ast.literal_eval(fixture.split("=",1)[1].strip()),dtype=float)
            centered=matrix-matrix.mean(axis=0)
            for name,data in (("unscaled",centered),("sample_standardised",centered/centered.std(axis=0,ddof=1))):
                expected=np.linalg.eigvalsh(data.T@data/(len(data)-1))[::-1]
                actual=control["controls"][name]
                np.testing.assert_allclose(actual["eigenvalues_sample_covariance"],expected,atol=1e-7)
                self.assertAlmostEqual(actual["first_two_retained_fraction"],float(expected[:2].sum()/expected.sum()),places=7)

    def test_independent_sql_oracle_and_pinned_fixtures(self):
        q,r=issue_tasks(1,"fixed")
        self.assertEqual((q,r),issue_tasks(1,"fixed"))
        self.assertNotEqual(q,issue_tasks(2,"fixed")[0])
        self.assertEqual([x["key"] for x in q],list(TASKS))
        self.assertTrue(all("novel_control" not in x for x in q))
        query="""WITH items AS (SELECT order_id,SUM(quantity*unit_price_cents-discount_cents) revenue,SUM(quantity*unit_cost_cents) cogs FROM order_items GROUP BY order_id), costs AS (SELECT order_id,CASE WHEN COUNT(*)=COUNT(cost_cents) THEN SUM(cost_cents) END cost FROM deliveries GROUP BY order_id)
SELECT o.order_id,i.revenue,i.cogs,o.delivery_fee_cents,c.cost,i.revenue+o.delivery_fee_cents-i.cogs-c.cost FROM orders o JOIN items i USING(order_id) LEFT JOIN costs c USING(order_id) WHERE o.status='completed' ORDER BY o.order_id"""
        for fixture,expected in ((q[0]["fixture"],r[0]["issued_control"]),(r[0]["fixture"],r[0]["novel_control"])):
            with sqlite3.connect(":memory:") as db:
                db.executescript(fixture)
                self.assertEqual([list(x) for x in db.execute(query)],expected)
        self.assertNotEqual(q[0]["fixture"],r[0]["fixture"])
        self.assertEqual(sum(x["minutes"] for x in q),120)
        for item in q[1:]:
            compile(item["fixture"],"<trusted fixture>","exec")

@override_settings(ALLOWED_HOSTS=[HOST,"testserver"], BIH_PUBLIC_LEARNING_ENABLED=True, BIH_DS101_GATEWAY_PRACTICAL_ENABLED=True)
class PracticalGatewayTests(TestCase):
    def setUp(self):
        self.user=self.participant("practical-candidate")
        self.other=self.participant("practical-other")
        self.assessor=self.participant("practical-reviewer")
        RoleGrant.objects.create(user=self.assessor,role=RoleGrant.Role.ASSESSOR)
        self.staff=get_user_model().objects.create_user(username="practical-staff",is_staff=True)
        self.client.force_login(self.user)
        self.foundation=patch("learning.ds101_gateway_practical_views.participant_foundation",return_value={"passed":True})
        self.modules=patch("learning.ds101_gateway_practical_views.module_verified",return_value=True)
        self.f=self.foundation.start();self.m=self.modules.start()
        self.addCleanup(self.foundation.stop);self.addCleanup(self.modules.stop)
    def participant(self,name):
        user=get_user_model().objects.create_user(username=name)
        User_Registration_Table.objects.create(user=user,study_path="DS",active_status="approved")
        return user
    def get(self,url):return self.client.get(url,HTTP_HOST=HOST)
    def post(self,url,data):return self.client.post(url,data,HTTP_HOST=HOST)
    def start(self):
        self.assertEqual(self.post(reverse(NS),{"action":"start"}).status_code,302)
        return GatewayPracticalAttempt.objects.get(user=self.user)
    def answers(self,revision=0,action="autosave",code="print(42)"):
        return dict(action=action,revision=str(revision),**{f"{k}_{f}":v for k in TASKS for f,v in (("code",code),("explanation","Reason"),("evidence","Output"))})
    def marks(self):
        return dict(feedback="Reviewed independently",**{f"{k}_{d}":str(v) for k in TASKS for d,v in DIMENSIONS.items()},**{f"{k}_verification":"Verified novel input and output" for k in TASKS})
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

    def test_gates_and_csrf(self):
        url=reverse(NS)
        with override_settings(BIH_DS101_GATEWAY_PRACTICAL_ENABLED=False):
            self.assertEqual(self.get(url).status_code,404)
            self.assertEqual(self.post(url,{"action":"start"}).status_code,404)
        self.assertEqual(self.client.get(url,HTTP_HOST="testserver").status_code,404)
        self.client.logout();self.assertEqual(self.get(url).status_code,403)
        self.client.force_login(self.user)
        self.f.return_value={"passed":False}
        self.assertEqual(self.post(url,{"action":"start"}).status_code,403)
        self.f.return_value={"passed":True}
        self.m.side_effect=lambda u,m:m!=6
        self.assertEqual(self.post(url,{"action":"start"}).status_code,403)
        self.m.side_effect=None
        secure=Client(enforce_csrf_checks=True);secure.force_login(self.user)
        self.assertEqual(secure.post(url,{"action":"start"},HTTP_HOST=HOST).status_code,403)
        self.assertFalse(GatewayPracticalAttempt.objects.exists())
    def test_full_workflow(self):
        self.assertEqual(self.get(reverse(NS)).status_code,200)
        self.assertFalse(GatewayPracticalAttempt.objects.exists())
        row=self.start()
        self.assertEqual(row.deadline-row.started_at,timedelta(minutes=120))
        self.assertEqual(self.start().pk,row.pk)
        url=reverse(NS+"_attempt",args=[row.pk]);review=reverse(NS+"_review",args=[row.pk])
        page=self.get(url)
        self.assertContains(page,"data-gateway-task=",count=4)
        self.assertContains(page,"data-python-fixture=",count=3)
        self.assertContains(page,"data-eng-fixture=",count=1)
        self.assertNotContains(page,row.reviewer_rubric[0]["criterion"])
        self.assertNotContains(page,"novel_control")
        self.assertIn("no-store",page["Cache-Control"])
        self.assertIn("noindex",page["X-Robots-Tag"])
        self.assertIn("frame-src 'self'",page["Content-Security-Policy"])
        result=self.post(url,self.answers(code="<script>not code</script>"))
        self.assertEqual(result.status_code,200)
        self.assertEqual(result.json()["revision"],1)
        self.assertContains(self.get(url),"&lt;script&gt;not code&lt;/script&gt;")
        self.assertEqual(self.post(url,self.answers()).status_code,409)
        self.assertEqual(self.post(url,self.answers(1,code="x"*6001)).status_code,400)
        self.client.force_login(self.other)
        self.assertEqual(self.get(url).status_code,404)
        self.assertEqual(self.post(url,self.answers(1)).status_code,404)
        self.assertEqual(self.get(review).status_code,403)
        self.client.force_login(self.assessor)
        self.assertEqual(self.get(review).status_code,403)
        self.client.force_login(self.user)
        self.assertEqual(self.post(url,self.answers(1,"submit")).status_code,302)
        row.refresh_from_db();self.assertEqual(row.status,"submitted")
        self.assertEqual(row.answers["b1"]["code"],"print(42)")
        self.assertEqual(self.post(url,self.answers(2)).status_code,409)
        self.client.force_login(self.staff);self.assertEqual(self.get(review).status_code,403)
        self.client.force_login(self.assessor)
        self.assertContains(self.get(review),"Novel independent fixture and control")
        self.assertEqual(self.post(review,self.marks()|{"b1_correctness":"3"}).status_code,400)
        self.assertEqual(self.post(review,self.marks()|{"b2_verification":""}).status_code,400)
        self.assertEqual(self.post(review,self.marks()).status_code,302)
        grade=GatewayPracticalGrade.objects.get(attempt=row)
        self.assertEqual(grade.total,20)
        self.assertEqual(set(grade.verification),set(TASKS))
        self.assertEqual(self.post(review,self.marks()).status_code,409)
        self.client.force_login(self.user)
        self.assertContains(self.get(url),"Verified practical result: 20/20")
        self.assertNotContains(self.get(url),"Verified novel input and output")
        RoleGrant.objects.create(user=self.user,role=RoleGrant.Role.ASSESSOR)
        self.assertEqual(self.get(review).status_code,404)
        self.assertFalse(LessonSubmission.objects.exists())
        self.assertFalse(SubmissionGrade.objects.exists())
    def test_deadline_freezes_saved_answers(self):
        row=self.start();url=reverse(NS+"_attempt",args=[row.pk])
        self.assertEqual(self.post(url,self.answers(code="saved")).status_code,200)
        with patch("learning.ds101_gateway_practical_views.now",return_value=row.deadline):
            self.assertContains(self.get(url),"Time ended")
            self.assertEqual(self.post(url,self.answers(1,code="late")).status_code,409)
        row.refresh_from_db()
        self.assertEqual(row.status,"expired")
        self.assertEqual(row.answers["b1"]["code"],"saved")
        self.assertEqual(row.submitted_at,row.deadline)
