"""Regression tests for CDF QA. Only trusted repository examples execute here."""
import json
import math
import sqlite3
import re
from collections import Counter
from django.contrib.auth import get_user_model
from django.template.loader import render_to_string
from django.test import TestCase, override_settings
from django.urls import reverse
from v4learning.models import PracticePack, LabDraft
from .cdf_review import bank, mock, DOMAINS, TYPES
from .sql_mastery import SEED, lessons, lab_catalogue, alignment_catalogue, SQL_LAB_SOURCE, ALIGNMENT_SOURCE
from .df_laboratories import catalogue, SOURCE
from .models import FoundationUnitProgress, FoundationPracticeAttempt, LessonSubmission
from .data_format_addendum import insert_addendum

class CDFQualityTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_superuser(username="cdf-qa-admin")
        self.client.force_login(self.user)

    def test_sql_fixture_constraints_and_transactions(self):
        db=sqlite3.connect(":memory:")
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(SEED)
        self.assertEqual(db.execute("SELECT stock FROM products WHERE product_id=101").fetchone(),(3,))
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute("UPDATE products SET stock=1.5 WHERE product_id=101")
        db.rollback()
        self.assertEqual(db.execute("SELECT stock FROM products WHERE product_id=101").fetchone(),(3,))
        db.executescript("BEGIN; UPDATE warehouses SET stock=stock-5 WHERE id=1; UPDATE warehouses SET stock=stock+5 WHERE id=2; COMMIT;")
        self.assertEqual(db.execute("SELECT stock FROM warehouses ORDER BY id").fetchall(),[(15,),(15,)])
        for opening,sold in ((20,6),(10,10),(50,0)):
            db.executescript(f"BEGIN; UPDATE products SET stock={opening} WHERE product_id=101; UPDATE products SET stock=stock-{sold} WHERE product_id=101 AND stock>={sold}; COMMIT;")
            self.assertEqual(db.execute("SELECT stock FROM products WHERE product_id=101").fetchone(),(opening-sold,))
        notes=next(row["notes"] for row in lessons() if row["id"]=="sql-03")
        ddl=re.search(r"~~~sql\n(.*?)~~~",notes,re.S).group(1)
        db.executescript(ddl)
        self.assertEqual({r[2] for r in db.execute("PRAGMA foreign_key_list(enrolments)")},{"students_normalised","courses"})
        db.execute("INSERT INTO lecturers VALUES(1,'A')")
        db.execute("INSERT INTO courses VALUES(1,'SQL',1)")
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute("INSERT INTO enrolments VALUES(999,1)")
        db.close()

    def test_review_bank_and_disjoint_mock_exams(self):
        rows=bank()
        self.assertEqual(Counter(q["type"] for q in rows),{"Conceptual":200,"Scenario-based":150,"Performance-based":50})
        ids=[]
        for i in range(1,6):
            questions=mock(i)
            self.assertEqual(len(questions),80)
            self.assertEqual(Counter(q["type"] for q in questions),{"Conceptual":40,"Scenario-based":30,"Performance-based":10})
            self.assertEqual(Counter(q["domain"] for q in questions),dict.fromkeys(DOMAINS,16))
            ids.extend(q["id"] for q in questions)
            self.assertContains(self.client.get(reverse("learning:cdf_review"),{"mock":i}),"Start 90-minute mock")
        self.assertEqual(len(set(ids)),400)
        self.assertContains(self.client.get(reverse("learning:cdf_review"),{"domain":DOMAINS[2],"kind":TYPES[1]}),"30 items")
        self.assertEqual(self.client.get(reverse("learning:cdf_review"),{"mock":6}).status_code,404)
        self.assertEqual(self.client.post(reverse("learning:cdf_review"),{"action":"grade"}).status_code,405)
        self.assertEqual(LessonSubmission.objects.count(),0)
        self.client.logout()
        self.assertNotEqual(self.client.get(reverse("learning:cdf_review")).status_code,200)

    def test_all_sql_pack_progress_and_draft_integrity(self):
        for source, catalog, lab_id in ((SOURCE,catalogue,"df001-l01"),(SQL_LAB_SOURCE,lab_catalogue,"sql-l08"),(ALIGNMENT_SOURCE,alignment_catalogue,"sql-l21")):
            revision, rows=catalog()
            pack=PracticePack.objects.create(revision=revision,source=source,approved=True,content={"laboratories":rows})
            LabDraft.objects.create(pack=pack,user=self.user,laboratory=lab_id,code='{"code":"original","reflection":"saved evidence"}',completed=True)
        url=reverse("learning:df_laboratories",args=["df001"])
        response=self.client.get(url)
        self.assertEqual(response.context["done"],3)
        self.assertEqual(response.context["total_labs"],25)
        self.assertContains(response,"3/25 self-completed")
        self.assertEqual(LabDraft.objects.filter(user=self.user,completed=True).count(),3)
        self.assertEqual(FoundationUnitProgress.objects.count(),0)
        self.assertEqual(FoundationPracticeAttempt.objects.count(),0)
        self.assertEqual(LessonSubmission.objects.count(),0)

    def test_math_and_teaching_examples(self):
        import statistics
        self.assertAlmostEqual(statistics.pstdev([98,99,100,101,102]),math.sqrt(2))
        self.assertAlmostEqual(statistics.pstdev([80,90,100,110,120]),math.sqrt(200))
        self.assertAlmostEqual(statistics.stdev([98,99,100,101,102]),math.sqrt(2.5))
        self.assertAlmostEqual(statistics.stdev([80,90,100,110,120]),math.sqrt(250))
        self.assertAlmostEqual(sum(x*f for x,f in zip([92,96,100,104,108],[3,19,54,19,5]))/100,100.16)
        self.assertAlmostEqual(1.96*math.sqrt(.08*.92/500),.0237798973925)
        for key, text in (("df005","Type II error"),("df006","Conflicting event"),("df008","restore creates version 3"),("df007","Dashboard implementation")):
            self.assertContains(self.client.get(reverse("learning:df_professional",args=[key])),text)
        for lesson in ("v4-01-functions-modules-and-classes","v4-02-arrays-and-vectorisation","v4-03-loading-and-inspecting-data","v4-06-bar-and-line-charts","v4-07-exploratory-data-analysis"):
            self.assertIn("Browser Studio alternative",insert_addendum(lesson,"original"))
        self.assertIn("pandas merge matches missing keys",insert_addendum("v4-05-merging","original"))
        self.assertContains(self.client.get(reverse("learning:df_laboratory",args=["df007","df007-l02"])),"data-cdf-dashboard")
        response=self.client.get(reverse("learning:foundation_v3",args=["capstone"]),{"stage":"lab"})
        self.assertContains(response,"data-cdf-capstone-extension")
        self.assertContains(response,"Official assessment rubric")
        self.assertEqual(LessonSubmission.objects.count(),0)
