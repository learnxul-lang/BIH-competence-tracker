"""V5 review release must not alter official assessment identities or writes."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .curriculum_v5 import core_review, professional_review, teaching_depth
from .cdf_review import bank, v5_bank, mock
from .foundation_v3 import units, VERSION, THRESHOLD, PASS_MARK
from .df_laboratories import catalogue
from .sql_mastery import lab_catalogue, alignment_catalogue
from .models import FoundationPracticeAttempt, FoundationUnitProgress, LessonSubmission, SubmissionGrade
from users.models import User_Registration_Table


class CurriculumV5Tests(TestCase):
    def test_catalogue_coverage_and_original_questions(self):
        official = {u["key"]: u for u in units() if u["kind"] == "lab"}
        drafts = core_review()
        self.assertEqual(set(official), set(drafts))
        questions = [q for r in drafts.values() for q in r["practice"]]
        self.assertEqual(len(questions), 102)
        self.assertEqual(len({q["id"] for q in questions}), 102)
        old_prompts = {q["prompt"] for u in official.values() for q in u["questions"]}
        self.assertTrue(old_prompts.isdisjoint(q["prompt"] for q in questions))
        self.assertEqual(sum(len(u["questions"]) for u in official.values()), 188)
        self.assertEqual(sum(len(u["tests"]) for u in official.values()), 102)
        self.assertEqual((THRESHOLD, PASS_MARK), (80, 65))
        self.assertEqual(VERSION, "v3-2026-12-11")
        p = professional_review()
        self.assertEqual({r["id"] for r in p["labs"]}, {r["id"] for r in catalogue()[1]})
        self.assertEqual({r["id"] for r in p["sql_labs"]},
                         {r["id"] for r in lab_catalogue()[1] + alignment_catalogue()[1]})
        self.assertEqual(len(p["phase_assessments"]), 6)
        self.assertEqual(len(teaching_depth()), 64)
        self.assertTrue({f"df{i:03}" for i in range(1,11)}.issubset(teaching_depth()))
        self.assertTrue({f"sql-{i:02}" for i in range(1,17)}.issubset(teaching_depth()))
        self.assertTrue(set(core_review()).issubset(teaching_depth()))

    def test_professional_bank_version_and_mocks(self):
        old, new = bank(), v5_bank()
        self.assertEqual(len(old), 400)
        self.assertEqual(len(new), 400)
        self.assertEqual([q for q in old if q["type"] == "Conceptual"],
                         [q for q in new if q["type"] == "Conceptual"])
        fresh = [q for q in new if q["type"] != "Conceptual"]
        self.assertEqual(len(fresh), 200)
        self.assertTrue({q["prompt"] for q in old}.isdisjoint(q["prompt"] for q in fresh))
        all_ids = [q["id"] for i in range(1, 6) for q in mock(i, "v5")]
        self.assertEqual(len(all_ids), len(set(all_ids)))
        self.assertEqual(len(all_ids), 400)
        self.assertTrue(all(len(mock(i, "original")) == len(mock(i, "v5")) == 80 for i in range(1, 6)))

    def test_review_gets_do_not_write_records(self):
        admin = get_user_model().objects.create_superuser(username="v5-review-admin")
        self.client.force_login(admin)
        for key in ("lab-01", "lab-08", "lab-25", "lab-34"):
            url = reverse("learning:foundation_v3", args=[key])
            page = self.client.get(url, {"stage": "practice"})
            self.assertContains(page, "data-v5-independent-practice")
            self.assertEqual(len(page.context["v5_independent_practice"]), 3)
            self.assertContains(self.client.get(url, {"stage": "lab"}), "data-v5-lab-review")
        self.assertContains(self.client.get(reverse("learning:df_laboratory", args=["df005", "df005-l01"])),
                            "data-v5-lab-review")
        self.assertContains(self.client.get(reverse("learning:sql_lab", args=["sql-l04"])),
                            "data-v5-lab-review")
        self.assertContains(self.client.get(reverse("learning:foundation_v3", args=["capstone"]),
                                            {"stage":"lab"}), "data-v5-milestone-review")
        for model in (FoundationPracticeAttempt, FoundationUnitProgress, LessonSubmission, SubmissionGrade):
            self.assertEqual(model.objects.count(), 0)

    def test_draft_proposals_not_visible_to_ordinary_learners(self):
        learner = get_user_model().objects.create_user(username="v5-review-learner")
        User_Registration_Table.objects.create(user=learner, active_status="approved", study_path="DS")
        self.client.force_login(learner)
        page = self.client.get(reverse("learning:df_laboratory", args=["df005","df005-l01"]))
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, "data-v5-lab-review")

    def test_all_executable_core_fixtures_and_immutability(self):
        from copy import deepcopy
        from .curriculum_v5 import executable_core_contracts, executable_core_preview
        from .foundation_v3 import json_equal
        from . import v5_reference_a, v5_reference_b
        contracts = executable_core_contracts()
        self.assertEqual(len(contracts), 34)
        self.assertEqual(len({r["revision"] for r in contracts.values()}), 34)
        checked = 0
        for key, row in contracts.items():
            reference = getattr(v5_reference_a if int(key[-2:]) <= 17 else v5_reference_b, row["function"])
            self.assertNotIn("review_cases", executable_core_preview(key))
            for case in row["cases"] + row["review_cases"]:
                with self.subTest(unit=key, case=case["name"]):
                    args = deepcopy(case["args"])
                    actual = reference(*args)
                    self.assertTrue(json_equal(actual, case["expected"]), (actual, case["expected"]))
                    self.assertTrue(json_equal(args, case["args"]), "Reference modified source data")
                    checked += 1
        self.assertEqual(checked, 136)

    def test_review_runtime_is_not_an_official_form(self):
        admin = get_user_model().objects.create_superuser(username="v5-executable-admin")
        self.client.force_login(admin)
        page = self.client.get(reverse("learning:foundation_v3", args=["lab-08"]), {"stage":"lab","v5_preview":"1"})
        self.assertContains(page, "data-v5-executable-review")
        self.assertContains(page, 'id="v5-review-cases"')
        self.assertNotContains(page, "Additional reviewer case")
        self.assertEqual(len(page.context["v5_executable_lab"]["cases"]), 3)
        self.assertEqual(page.context["version"], VERSION)
        self.assertEqual(LessonSubmission.objects.count(), 0)

    def test_all_professional_review_fixtures(self):
        from copy import deepcopy
        from .curriculum_v5 import executable_professional_contracts, mastery_transfer_bank
        from .foundation_v3 import json_equal
        from . import v5_professional_reference_a as ref_a, v5_professional_reference_b as ref_b
        rows = executable_professional_contracts()
        self.assertEqual(len(rows), 42)
        self.assertEqual(len(mastery_transfer_bank()),34)
        count = 0
        for key,row in rows.items():
            reference = getattr(ref_b if key.startswith("df005-") else ref_a, row["function"])
            for case in row["cases"]:
                with self.subTest(unit=key, case=case["name"]):
                    args=deepcopy(case["args"])
                    result=reference(*args)
                    self.assertTrue(json_equal(result,case["expected"]),(result,case["expected"]))
                    self.assertTrue(json_equal(args,case["args"]))
                    count+=1
        self.assertEqual(count,87)

    def test_sql_independent_review_databases(self):
        import sqlite3,json
        from .curriculum_v5 import ROOT, executable_sql_contracts
        from .v5_sql_reference import lookup_names
        from .foundation_v3 import json_equal
        refs = json.loads((ROOT / "sql_references.json").read_text(encoding="utf-8"))
        rows = executable_sql_contracts()
        self.assertEqual(len(rows),22)
        self.assertEqual(len(refs),21)
        count=0
        for key,row in rows.items():
            for case in row["cases"]:
                with self.subTest(unit=key,case=case["name"]):
                    if row["language"]=="python":
                        actual=lookup_names(*case["args"])
                    else:
                        db=sqlite3.connect(":memory:")
                        try:
                            db.execute("PRAGMA foreign_keys=ON")
                            db.executescript(case["setup"])
                            actual=[list(r) for r in db.execute(refs[key])]
                        finally:
                            db.close()
                    self.assertTrue(json_equal(actual,case["expected"]),(actual,case["expected"]))
                    count+=1
        self.assertEqual(count,44)

    def test_all_preview_routes_and_historical_records_remain_identical(self):
        import json
        from django.utils import timezone
        from .foundation_v3 import LESSON_KEY, REVISION, activity_key
        from .mastery import VERSION as MASTERY_VERSION
        from .models import MasteryStudyRecord, MasteryStudyAttempt
        from .df_laboratories import SOURCE
        from .sql_mastery import SQL_LAB_SOURCE
        from v4learning.models import PracticePack, LabDraft
        admin = get_user_model().objects.create_superuser(username="v5-old-record-audit")
        self.client.force_login(admin)
        official = LessonSubmission.objects.create(user=admin, lesson_key=LESSON_KEY, revision=REVISION,
            activity_key=activity_key("lab-01",1), activity_title="Old lab", lesson_title="Historical curriculum",
            answer="original historical solution", status="submitted", submitted_at=timezone.now())
        SubmissionGrade.objects.create(submission=official, grader=admin, practical=51, defence=23,
            documentation=9, feedback="Original feedback")
        FoundationUnitProgress.objects.create(user=admin,version=VERSION,unit="lab-01",
            learned=True,demonstrated=True,last_stage="results")
        FoundationPracticeAttempt.objects.create(user=admin,version=VERSION,unit="lab-01",
            answers={"original":"answer"},correct=5,total=6)
        record=MasteryStudyRecord.objects.create(user=admin,version=MASTERY_VERSION,unit="lab-01",
            responses={"original":"answer"})
        MasteryStudyAttempt.objects.create(record=record,question="old",concept="original",prompt="old",
            expected="old",answer="old",explanation="old",correct=True,next_due=timezone.now())
        for source, (revision,labs) in ((SOURCE,catalogue()),(SQL_LAB_SOURCE,lab_catalogue())):
            pack=PracticePack.objects.create(revision=revision,source=source,content={"laboratories":labs},approved=True)
            LabDraft.objects.create(pack=pack,user=admin,laboratory=labs[0]["id"],
                code=json.dumps({"code":"old saved code","reflection":"old reflection"}),completed=True)
        models=(LessonSubmission,SubmissionGrade,FoundationUnitProgress,FoundationPracticeAttempt,
                MasteryStudyRecord,MasteryStudyAttempt,PracticePack,LabDraft)
        def snapshot():
            return [list(model.objects.order_by("pk").values()) for model in models]
        before=snapshot()
        urls=[(reverse("learning:foundation_v3",args=[key]),{"stage":"lab","v5_preview":"1"})
              for key in core_review()]
        urls.extend((reverse("learning:df_laboratory",args=[lab["competency"],lab["id"]]),{"v5_preview":"1"})
                    for lab in catalogue()[1])
        urls.extend((reverse("learning:sql_lab",args=[lab["id"]]),{"v5_preview":"1"})
                    for lab in lab_catalogue()[1]+alignment_catalogue()[1])
        self.assertEqual(len(urls),98)
        for url,query in urls:
            with self.subTest(url=url):
                page=self.client.get(url,query)
                self.assertEqual(page.status_code,200)
                self.assertContains(page,"data-v5-executable-review",count=1)
                self.assertContains(page,'id="v5-review-code"',count=1)
                self.assertContains(page,'id="v5-review-cases"',count=1)
        self.assertEqual(snapshot(),before)
        learner=get_user_model().objects.create_user(username="v5-no-preview")
        User_Registration_Table.objects.create(user=learner,active_status="approved",study_path="DS")
        self.client.force_login(learner)
        for url,query in [urls[34],urls[-1]]:
            page=self.client.get(url,query)
            self.assertEqual(page.status_code,200)
            self.assertNotContains(page,"data-v5-executable-review")
