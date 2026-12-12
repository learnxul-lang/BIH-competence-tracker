from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from users.models import RoleGrant

class DashboardTests(TestCase):
    def test_staff_flag_alone_does_not_grant_bih_access(self):
        staff = User.objects.create_user(username="staff", is_staff=True)
        self.client.force_login(staff)
        self.assertEqual(self.client.get(reverse("dashboard:admin_dashboard")).status_code, 403)
        RoleGrant.objects.create(user=staff, role="administrator")
        self.assertEqual(self.client.get(reverse("dashboard:admin_dashboard")).status_code, 200)

    def test_django_admin_login_redirects_to_bih(self):
        self.assertRedirects(self.client.get(reverse("admin:login")), reverse("users:login"), fetch_redirect_response=False)


from learning.catalog import load_catalog, available_items
from learning.models import LessonReview, PersonalLesson, LessonChecklist, LessonSubmission, SubmissionGrade
from users.models import User_Registration_Table
from django.utils import timezone


class ParticipantDashboardTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="dashboard-owner")
        self.profile = User_Registration_Table.objects.create(user=self.user, full_name="Learning Participant", study_path="FRT_DEV", level="BGR", active_status="approved")
        self.other = User.objects.create_user(username="other-dashboard-owner")
        self.revision, items = available_items("FRT_DEV")
        self.item, self.second = items[:2]
        self.key = self.item["key"]
        self.client.force_login(self.user)
        self.url = reverse("dashboard:participant")

    def publish(self, item, status="published"):
        return LessonReview.objects.create(lesson_key=item["key"], revision=self.revision, status=status, rights_basis="Synthetic test", quality_checked=True)

    def submission(self, user=None, status="submitted", key=None, activity="a", revision=None):
        return LessonSubmission.objects.create(user=user or self.user, lesson_key=key or self.key, revision=revision or self.revision, activity_key=activity,
            activity_title="Practice " + activity, lesson_title="Lesson title", answer="private answer", status=status, submitted_at=timezone.now() if status=="submitted" else None)

    def grade(self, submission, practical, defence, documentation):
        return SubmissionGrade.objects.create(submission=submission, practical=practical, defence=defence, documentation=documentation, feedback="Feedback")

    def test_empty_dashboard_no_fake_scores_or_dead_task_links(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Learning Participant")
        self.assertContains(response, "Front-End Development")
        self.assertContains(response, "Beginner")
        self.assertContains(response, "No published lessons yet")
        self.assertContains(response, "No published marks yet")
        self.assertNotContains(response, reverse("learning:create_task"))
        self.assertNotContains(response, reverse("learning:task_list"))
        self.assertIsNone(response.context["average_score"])
        self.assertIsNone(response.context["completion_percent"])
        self.assertIn("no-store", response["Cache-Control"])

    def test_metrics_count_latest_grade_only_and_scope_to_owner_and_published_revision(self):
        self.publish(self.item)
        self.publish(self.second, status="blocked")
        PersonalLesson.objects.create(user=self.user, lesson_key=self.key, revision=self.revision, progress="completed", bookmarked=True)
        PersonalLesson.objects.create(user=self.other, lesson_key=self.key, revision=self.revision, progress="completed")
        LessonChecklist.objects.create(user=self.user, lesson_key=self.key, revision=self.revision, activity_key="x")
        LessonChecklist.objects.create(user=self.other, lesson_key=self.key, revision=self.revision, activity_key="x")
        first = self.submission(activity="assessed")
        self.grade(first, 10,10,10)
        self.grade(first, 50,25,5)
        second = self.submission(activity="second")
        self.grade(second, 30,20,0)
        self.submission(activity="waiting")
        draft = self.submission(status="draft",activity="draft")
        self.grade(self.submission(user=self.other,activity="other-secret"),60,30,10)
        self.grade(self.submission(key=self.second["key"],activity="blocked-secret"),60,30,10)
        self.grade(self.submission(revision="0"*40,activity="old-secret"),60,30,10)
        response = self.client.get(self.url)
        self.assertEqual(response.context["published_count"],1)
        self.assertEqual(response.context["completion_percent"],100)
        self.assertEqual(response.context["check_count"],1)
        self.assertEqual(response.context["submitted_count"],3)
        self.assertEqual(response.context["assessed_count"],2)
        self.assertEqual(response.context["awaiting_count"],1)
        self.assertEqual(response.context["draft_count"],1)
        self.assertEqual(response.context["average_score"],65.0)
        self.assertContains(response,"80/100")
        self.assertContains(response,"#submission-" + draft.activity_key)
        for secret in ("other-secret","blocked-secret","old-secret","private answer"):
            self.assertNotContains(response,secret)
        self.assertIsNone(response.context["resume"])

    def test_resume_current_activity_and_role_links(self):
        self.publish(self.item)
        self.publish(self.second)
        PersonalLesson.objects.create(user=self.user, lesson_key=self.second["key"], revision=self.revision, progress="in_progress")
        response = self.client.get(self.url)
        self.assertEqual(response.context["resume"]["key"], self.second["key"])
        self.assertContains(response,"Resume")
        self.assertNotContains(response, reverse("learning:grading_inbox"))
        RoleGrant.objects.create(user=self.user, role="assessor")
        self.assertContains(self.client.get(self.url), "Switch workspace")
        self.assertNotContains(self.client.get(self.url), reverse("learning:grading_inbox"))
        self.assertRedirects(self.client.post(reverse("users:switch_workspace"), {"role":"assessor"}), reverse("dashboard:assessor"), fetch_redirect_response=False)
        self.assertContains(self.client.get(reverse("dashboard:assessor")), reverse("learning:grading_inbox"))
        self.profile.active_status="suspended"
        self.profile.save(update_fields=["active_status"])
        self.assertEqual(self.client.get(self.url).status_code,403)

    def test_compact_dashboard_keeps_explanations_collapsed_and_quick_links(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'class="ux-launchpad participant-hub compact-hub"')
        self.assertContains(response, 'class="ux-main-action"', count=1)
        self.assertNotContains(response, 'class="hub-tools"')
        self.assertContains(response, reverse("learning:engineering_studio"))
        self.assertContains(response, reverse("learning:saved_lessons"))
        self.assertContains(response, reverse("learning:my_submissions"))
        self.assertContains(response, '<details class="ux-panel ux-disclosure">')
        self.assertNotContains(response, '<details class="ux-panel ux-disclosure" open')
        self.assertNotContains(response, "Learn. Practise. Demonstrate competence.")
        self.assertContains(response, "Lessons marked complete")
        self.assertContains(response, "No published marks yet")


    def test_journey_navigation_and_general_pathways_do_not_invent_stage_completion(self):
        from django.contrib.staticfiles import finders
        self.publish(self.item)
        response = self.client.get(self.url)
        self.assertContains(response, "Your learning journey")
        self.assertContains(response, "Desktop workspace navigation")
        self.assertContains(response, "Mobile workspace navigation")
        self.assertContains(response, "images/bih-logo.svg")
        self.assertContains(response, "dashboard/journey.css")
        self.assertIsNotNone(finders.find("dashboard/journey.css"))
        self.assertContains(response, 'aria-current="page"')
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        journey = response.context["journey"]
        self.assertFalse(journey["foundation"])
        self.assertEqual([s["title"] for s in journey["steps"]],
                         ["Learn", "Demonstration", "Practice", "Assessment"])
        self.assertTrue(all(not s["state"] for s in journey["steps"]))
        self.assertEqual(journey["continue_url"], reverse("learning:lesson", args=[self.key]))
        self.assertEqual(journey["steps"][2]["url"], reverse("learning:engineering_studio"))

    def test_foundation_journey_only_links_to_unlocked_stages(self):
        from learning.foundation_v3 import VERSION, units
        from learning.models import FoundationUnitProgress, FoundationPracticeAttempt
        self.profile.study_path = "DS"
        self.profile.save(update_fields=["study_path"])
        key = units()[0]["key"]
        base = reverse("learning:foundation_v3", args=[key])
        response = self.client.get(self.url)
        self.assertContains(response, "Common Data Foundations")
        self.assertContains(response, "Required before specialist access")
        journey = response.context["journey"]
        self.assertTrue(journey["foundation"])
        self.assertEqual(journey["continue_url"], base + "?stage=learn")
        self.assertEqual([s["url"] for s in journey["steps"]], [base + "?stage=learn", None, None, None, None])
        progress = FoundationUnitProgress.objects.create(user=self.user, version=VERSION, unit=key, learned=True)
        journey = self.client.get(self.url).context["journey"]
        self.assertEqual(journey["continue_url"], base + "?stage=demo")
        self.assertIsNone(journey["steps"][2]["url"])
        progress.demonstrated = True
        progress.save()
        journey = self.client.get(self.url).context["journey"]
        self.assertEqual(journey["continue_url"], base + "?stage=practice")
        self.assertIsNone(journey["steps"][3]["url"])
        FoundationPracticeAttempt.objects.create(user=self.user, version=VERSION, unit=key,
                                                answers={}, correct=5, total=5)
        journey = self.client.get(self.url).context["journey"]
        self.assertEqual(journey["continue_url"], base + "?stage=lab")
        self.assertEqual(journey["steps"][3]["url"], base + "?stage=lab")
        self.assertIsNone(journey["steps"][4]["url"])
        self.assertFalse(self.client.get(self.url).context["foundation_gate"]["passed"])
