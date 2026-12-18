"""SQL mastery integrity: trusted fixture queries only, no server-side learner execution."""
import sqlite3
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from v4learning.models import PracticePack, LabDraft
from .sql_mastery import lessons, lab_catalogue, SEED, LEGACY_PRACTICE, SQL_LAB_SOURCE, WAREHOUSE_SEED, alignment_catalogue, ALIGNMENT_SOURCE
from .df_laboratories import catalogue, SOURCE
from .models import FoundationUnitProgress, FoundationPracticeAttempt, LessonSubmission

class SQLMasteryTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(username="sql-mastery-admin")
        self.client.force_login(self.user)

    def test_catalogue_and_routes(self):
        self.assertEqual(len(lessons()),16)
        self.assertEqual(sum(len(row["questions"]) for row in lessons()),125)
        visuals = [v for row in lessons() for v in row["visuals"]]
        self.assertEqual(len(visuals),len({v["id"] for v in visuals}))
        self.assertEqual(len(visuals),59)
        overview = self.client.get(reverse("learning:df_professional",args=["df001"]))
        self.assertContains(overview,"Open practical laboratories (25)")
        for item in lessons():
            url = reverse("learning:sql_lesson",args=[item["id"]])
            self.assertContains(overview,url)
            response = self.client.get(url)
            self.assertContains(response,item["number"])
            self.assertContains(response,item["title"])
            self.assertContains(response,"data-eng-run")
            self.assertEqual(response.context["lesson"],item)
            self.assertContains(response,'data-course-module="07"')
        self.assertEqual(self.client.get(reverse("learning:sql_lesson",args=["sql-17"])).status_code,404)

    def test_reference_queries_and_seed(self):
        connection=sqlite3.connect(":memory:")
        connection.execute("PRAGMA foreign_keys=ON")
        connection.executescript(SEED)
        self.assertEqual(connection.execute("SELECT COUNT(*) FROM measurements").fetchone()[0],10000)
        self.assertEqual(connection.execute("SELECT COUNT(*) FROM products").fetchone()[0],5)
        self.assertEqual(connection.execute("SELECT AVG(price) FROM products").fetchone()[0],2588)
        for lab in lab_catalogue()[1]:
            with self.subTest(lab=lab["id"]):
                self.assertEqual(len(lab["tasks"]),4)
                if lab["reference"]:
                    self.assertEqual([list(row) for row in connection.execute(lab["reference"])],lab["cases"][0]["expected"])
        connection.close()

    def test_all_lab_routes_preserve_old_pack(self):
        revision, old = catalogue()
        oldpack=PracticePack.objects.create(revision=revision,source=SOURCE,approved=True,content={"laboratories":old})
        olddraft=LabDraft.objects.create(pack=oldpack,user=self.user,laboratory="df001-l01",code='{"code":"old work","reflection":"old reflection"}',completed=True)
        response=self.client.get(reverse("learning:df_laboratories",args=["df001"]))
        self.assertEqual(len(response.context["labs"]),3)
        self.assertEqual(len(response.context["sql_lab_links"]),22)
        self.assertEqual(len(LEGACY_PRACTICE),3)
        rev,labs=lab_catalogue()
        for item in labs:
            url=reverse("learning:sql_lab",args=[item["id"]])
            self.assertContains(response,url)
            result=self.client.get(url)
            self.assertContains(result,item["title"])
            self.assertContains(result,"data-eng-run")
            self.assertNotIn("reference",result.context["lab"])
        self.assertFalse(PracticePack.objects.filter(source=SQL_LAB_SOURCE).exists())
        url=reverse("learning:sql_lab",args=["sql-l08"])
        payload={"revision":rev,"action":"complete","code":"SELECT 1;","reflection":"Example saved investigation"}
        self.assertEqual(self.client.post(url,payload).status_code,302)
        self.assertContains(self.client.get(url),"Example saved investigation")
        olddraft.refresh_from_db()
        self.assertTrue(olddraft.completed)
        self.assertIn("old work",olddraft.code)
        self.assertContains(self.client.get(reverse("learning:df_laboratory",args=["df001","df001-l01"])),"old work")
        self.assertEqual(self.client.post(url,{**payload,"revision":"invalid"}).status_code,400)
        for model in (FoundationUnitProgress,FoundationPracticeAttempt,LessonSubmission):
            self.assertEqual(model.objects.count(),0)
        other=get_user_model().objects.create_superuser(username="other-sql-learner")
        self.client.force_login(other)
        self.assertNotContains(self.client.get(url),"Example saved investigation")
        self.client.logout()
        self.assertNotEqual(self.client.get(url).status_code,200)


    def test_alignment_reference_results_and_history(self):
        db=sqlite3.connect(":memory:")
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(SEED)
        db.executescript(WAREHOUSE_SEED)
        self.assertEqual(db.execute("SELECT SUM(quantity*unit_price_cents) FROM dw_fact_sales").fetchone()[0],174000)
        self.assertEqual(db.execute("SELECT customer_key FROM dw_customer_history WHERE '2027-07-01'>=valid_from AND (valid_to IS NULL OR '2027-07-01'<valid_to)").fetchall(),[(2,)])
        self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(),[])
        rev, labs=alignment_catalogue()
        for lab in labs:
            with self.subTest(lab=lab["id"]):
                response=self.client.get(reverse("learning:sql_lab",args=[lab["id"]]))
                self.assertContains(response,lab["title"])
                self.assertNotIn("reference",response.context["lab"])
                if lab.get("language")=="python":
                    self.assertContains(response,"data-python-test")
                    ns={}
                    exec(compile(lab["reference"],"trusted_reference","exec"),ns)
                    for case in lab["cases"]:
                        self.assertEqual(ns[case["function"]](*case["args"]),case["expected"])
                else:
                    self.assertContains(response,"data-eng-test")
                    self.assertEqual([list(r) for r in db.execute(lab["reference"])],lab["cases"][0]["expected"])
        db.close()
        previous_rev, old_labs=lab_catalogue()
        old_pack=PracticePack.objects.create(revision=previous_rev,source=SQL_LAB_SOURCE,approved=True,content={"laboratories":old_labs})
        draft=LabDraft.objects.create(pack=old_pack,user=self.user,laboratory="sql-l08",code='{"code":"SELECT 42;","reflection":"original"}',completed=True)
        url=reverse("learning:sql_lab",args=["sql-l21"])
        self.assertEqual(self.client.post(url,{"revision":rev,"action":"complete","code":"SELECT 1;","reflection":"new investigation"}).status_code,302)
        self.assertTrue(PracticePack.objects.filter(revision=rev,source=ALIGNMENT_SOURCE).exists())
        self.assertContains(self.client.get(reverse("learning:sql_lab",args=["sql-l08"])),"SELECT 42;")
        draft.refresh_from_db()
        self.assertTrue(draft.completed)
        self.assertEqual(FoundationUnitProgress.objects.count(),0)
