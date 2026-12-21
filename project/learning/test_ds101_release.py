"""Cross-module invariants and cumulative progression without changing legacy grades."""
import re
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils.html import escape
from users.models import User_Registration_Table
from .ds101 import lessons
from .ds101_competency import catalogue, module_verified, practice_version
from .ds101_mastery import mastery_questions
from .models import FoundationPracticeAttempt, LessonSubmission, SubmissionGrade
from unittest.mock import patch

HOST="learn.beaconinnovationhub.co.za"

@override_settings(ALLOWED_HOSTS=[HOST,"testserver"],BIH_PUBLIC_LEARNING_ENABLED=True)
class ReleaseTeaching(SimpleTestCase):
    def test_all_lessons_and_inventory(self):
        totals=[0,0,0,0,0]
        ids=set()
        for module in range(1,7):
            rows=lessons(module)
            _,bank=catalogue(module)
            totals[0]+=len(rows)
            totals[2]+=len(bank["questions"])
            totals[3]+=len(bank["labs"])
            for row in rows:
                with self.subTest(lesson=row["key"]):
                    response=self.client.get(reverse("public_learning:ds101_lesson",args=[row["key"]]),HTTP_HOST=HOST)
                    self.assertContains(response,escape(row["title"]))
                    self.assertContains(response,"Worked industry investigation")
                    self.assertNotContains(response,"assessor_tests")
                    self.assertNotContains(response,"Independent generated case")
                    for chunk in row["chunks"]:
                        for name in ("simulation","demo","algorithm","linear","calculus","probability"):
                            if chunk.get(name):
                                val=chunk[name]
                                key=(module,val["id"] if isinstance(val,dict) else val)
                                self.assertNotIn(key,ids)
                                ids.add(key)
                                totals[1]+=1
                        if chunk.get("application"):
                            totals[4]+=1
                    self.assertContains(response,"data-ds101-application=")
        self.assertEqual(totals,[38,74,190,36,73])

@override_settings(ALLOWED_HOSTS=[HOST,"testserver"],BIH_PUBLIC_LEARNING_ENABLED=True)
class ReleaseProgression(TestCase):
    @patch("learning.ds101_competency.participant_foundation",return_value={"passed":True})
    def test_six_module_progression_and_formative_isolation(self,foundation):
        user=get_user_model().objects.create_user(username="ds101-release-participant")
        User_Registration_Table.objects.create(user=user,study_path="DS",active_status="approved")
        staff=get_user_model().objects.create_superuser(username="ds101-release-reviewer")
        self.client.force_login(user)
        for module in range(1,7):
            rev,bank=catalogue(module)
            prefix="public_learning:ds101_" if module==1 else f"public_learning:ds101_m{module:02}_"
            url=reverse(prefix+"activity",args=["mastery"])
            before=FoundationPracticeAttempt.objects.filter(user=user).count()
            page=self.client.get(url,HTTP_HOST=HOST)
            self.assertContains(page,"Applied mastery practice")
            self.assertNotContains(page,"expected ")
            qs=mastery_questions(user,rev,module,0)
            response=self.client.post(url,{"revision":rev,"variant":0,**{f"number{i}":str(q["expected"]) for i,q in enumerate(qs)}},HTTP_HOST=HOST)
            self.assertContains(response,"Correct —",count=3)
            self.assertEqual(FoundationPracticeAttempt.objects.filter(user=user).count(),before)
            self.assertFalse(module_verified(user,module))
            total=len(bank["questions"])
            FoundationPracticeAttempt.objects.create(user=user,version=practice_version(rev,module),unit=f"module-{module:02}",answers={},correct=total,total=total)
            for activity in [l["id"] for l in bank["labs"]]+["assessment"]:
                row=LessonSubmission.objects.create(user=user,lesson_key=f"ds101-module-{module:02}",revision=rev,activity_key=activity,status="submitted",activity_title=activity,lesson_title="DS101")
                SubmissionGrade.objects.create(submission=row,grader=staff,practical=50,defence=24,documentation=8,feedback="Independent verification fixture")
            self.assertTrue(module_verified(user,module))
            self.assertTrue(all(module_verified(user,i) for i in range(1,module+1)))
        self.assertEqual(LessonSubmission.objects.filter(user=user).count(),42)
        self.assertEqual(SubmissionGrade.objects.filter(submission__user=user).count(),42)
