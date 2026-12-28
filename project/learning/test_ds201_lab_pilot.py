"""Protected pilot tests: real Django client, DB, templates and qualification rows."""
from datetime import timedelta
from unittest.mock import patch
import contextlib
import subprocess
import sys

from django.contrib.auth import get_user_model
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from users.models import User_Registration_Table
from .ds201_lab_access import (gateway_passed, THEORY_VERSION, PRACTICAL_VERSION,
                               PROJECT_VERSION, SUPERVISED_VERSION)
from .ds201_lab_pilot import LAB_IDS, VERSION, fixture_source, lab_snapshots
from .models import (DS201LabAttempt, GatewayTheoryAttempt, GatewayTheoryGrade,
                     GatewayPracticalAttempt, GatewayPracticalGrade,
                     GatewayProjectAttempt, GatewayProjectGrade,
                     GatewaySupervisedSession, GatewayDefenceGrade, GatewayLiveCodingGrade,
                     LessonSubmission, SubmissionGrade)

HOST = "learn.beaconinnovationhub.co.za"
NS = "public_learning:"


def user_with_profile(name, path="DS", status="approved"):
    user = get_user_model().objects.create_user(username=name)
    User_Registration_Table.objects.create(user=user, study_path=path, active_status=status)
    return user


def official_results(user, reviewer, scores=(12, 16, 32, 12, 8)):
    """Synthetic official rows; only used in isolated test database."""
    now = timezone.now()
    common = dict(user=user, started_at=now-timedelta(days=1),
                  deadline=now+timedelta(hours=1), submitted_at=now, status="submitted")
    theory = GatewayTheoryAttempt.objects.create(**common, version=THEORY_VERSION,
                                                questions=[], reviewer_rubric=[])
    practical = GatewayPracticalAttempt.objects.create(**common, version=PRACTICAL_VERSION,
                                                      questions=[], reviewer_rubric=[])
    project = GatewayProjectAttempt.objects.create(**common, version=PROJECT_VERSION, rubric=[])
    grade = dict(reviewer=reviewer, marks={}, feedback="Synthetic independent review")
    a = GatewayTheoryGrade.objects.create(attempt=theory, total=scores[0], **grade)
    b = GatewayPracticalGrade.objects.create(attempt=practical, total=scores[1], verification={}, **grade)
    c = GatewayProjectGrade.objects.create(attempt=project, total=scores[2],
                                           repository_verified=True, verification={}, **grade)
    session = GatewaySupervisedSession.objects.create(
        project=project, assessor=reviewer, scheduled_by=reviewer,
        version=SUPERVISED_VERSION, scheduled_at=now, phase="coding_done",
        defence_questions=[], challenge={}, private_control={}, coding_submitted_at=now)
    d = GatewayDefenceGrade.objects.create(session=session, total=scores[3], verification={}, **grade)
    e = GatewayLiveCodingGrade.objects.create(session=session, total=scores[4], verification={}, **grade)
    return a, b, c, d, e


class FixtureContract(SimpleTestCase):
    def test_all_six_python_starters_and_fixture_types(self):
        snapshots = lab_snapshots()
        self.assertEqual(tuple(snapshots), LAB_IDS)
        expected = ("Are experienced", "Population size: 12", "deadline_met True bool",
                    "Groups:", "Voluntary mentorship", "Record count: 12")
        for key, marker in zip(LAB_IDS, expected):
            with self.subTest(key=key):
                spec = snapshots[key]
                # Only trusted repository-owned starter/fixture, in a test subprocess.
                run = subprocess.run([sys.executable, "-I", "-c", fixture_source(spec) + "\n" + spec["starter"]],
                                     capture_output=True, text=True, timeout=10)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertIn(marker, run.stdout)
                self.assertLessEqual(len(fixture_source(spec)), 8000)
                self.assertEqual(sum(r["maximum"] for r in spec["rubric"]), 10)


@override_settings(ALLOWED_HOSTS=[HOST, "testserver"],
                   BIH_PUBLIC_LEARNING_ENABLED=True,
                   BIH_DS201_MODULE00_LABS_ENABLED=True)
class ProtectedPilot(TestCase):
    def setUp(self):
        self.learner = user_with_profile("ds201-learner")
        self.other = user_with_profile("ds201-other")
        self.reviewer = get_user_model().objects.create_user(username="ds201-reviewer")
        self.grades = official_results(self.learner, self.reviewer)
        official_results(self.other, self.reviewer)
        self.client.force_login(self.learner)
        self.addCleanup(self.client.logout)
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(override_settings(
            BIH_DS201_MODULE00_PILOT_USER_IDS=f"{self.learner.pk},{self.other.pk}"))
        self.foundation = self.stack.enter_context(patch(
            "learning.ds201_lab_access.participant_foundation", return_value={"passed": True}))
        self.modules = self.stack.enter_context(patch(
            "learning.ds201_lab_access.module_verified", return_value=True))
        self.index = reverse(NS + "ds201_lab_index")

    def start(self, key=LAB_IDS[0], client=None):
        client = client or self.client
        url = reverse(NS + "ds201_lab_start", args=[key])
        response = client.post(url, {"action": "start"}, HTTP_HOST=HOST)
        self.assertEqual(response.status_code, 302)
        return response["Location"]

    def post(self, url, **overrides):
        data = {"action": "save", "revision": "0", "code": "print(123)",
                "explanation": "Findings and limitations", "evidence": "123"}
        data.update(overrides)
        return self.client.post(url, data, HTTP_HOST=HOST)

    def test_disabled_flag_wrong_host_and_no_get_writes(self):
        with self.settings(BIH_DS201_MODULE00_LABS_ENABLED=False):
            self.assertEqual(self.client.get(self.index, HTTP_HOST=HOST).status_code, 404)
            self.assertEqual(self.client.post(reverse(NS+"ds201_lab_start", args=[LAB_IDS[0]]),
                                              {"action":"start"}, HTTP_HOST=HOST).status_code, 404)
        with self.settings(BIH_PUBLIC_LEARNING_ENABLED=False):
            self.assertEqual(self.client.get(self.index, HTTP_HOST=HOST).status_code, 404)
        self.assertEqual(self.client.get(self.index, HTTP_HOST="testserver").status_code, 404)
        self.assertEqual(self.client.get(self.index, HTTP_HOST=HOST).status_code, 200)
        self.assertEqual(self.client.get(reverse(NS+"ds201_lab_start", args=[LAB_IDS[0]]),
                                         HTTP_HOST=HOST).status_code, 405)
        self.assertFalse(DS201LabAttempt.objects.exists())

    def test_anon_unapproved_wrong_path_and_unqualified(self):
        for user in (None, user_with_profile("pending", status="pending"),
                     user_with_profile("suspended", status="suspended"),
                     user_with_profile("engineer", path="DE"),
                     user_with_profile("no-official-results"),
                     get_user_model().objects.create_superuser(username="admin-only")):
            self.client.logout()
            if user:
                self.client.force_login(user)
            self.assertEqual(self.client.get(self.index, HTTP_HOST=HOST).status_code, 403)
        self.assertFalse(DS201LabAttempt.objects.exists())

    def test_cdf_and_every_ds101_module_are_required(self):
        self.foundation.return_value = {"passed": False}
        self.assertEqual(self.client.get(self.index, HTTP_HOST=HOST).status_code, 403)
        self.foundation.return_value = {"passed": True}
        for m in range(1, 7):
            self.modules.side_effect = lambda user, module: module != m
            self.assertEqual(self.client.get(self.index, HTTP_HOST=HOST).status_code, 403)
        self.modules.side_effect = None
        self.assertEqual(self.client.get(self.index, HTTP_HOST=HOST).status_code, 200)

    def test_real_gateway_score_thresholds_and_review_integrity(self):
        self.assertTrue(gateway_passed(self.learner))
        a,b,c,d,e = self.grades
        for grade, low in zip(self.grades, (8,11,23,8,5)):
            old = grade.total
            type(grade).objects.filter(pk=grade.pk).update(total=low)
            self.assertFalse(gateway_passed(self.learner))
            type(grade).objects.filter(pk=grade.pk).update(total=old)
        for grade, mark in zip(self.grades, (9,12,24,9,6)):
            type(grade).objects.filter(pk=grade.pk).update(total=mark)
        self.assertFalse(gateway_passed(self.learner))  # Each section passes; total is only 60.
        for grade, mark in zip(self.grades, (12,16,32,12,8)):
            type(grade).objects.filter(pk=grade.pk).update(total=mark)
        GatewayProjectGrade.objects.filter(pk=c.pk).update(repository_verified=False, total=0)
        self.assertFalse(gateway_passed(self.learner))
        GatewayProjectGrade.objects.filter(pk=c.pk).update(repository_verified=True, total=32)
        GatewayLiveCodingGrade.objects.filter(pk=e.pk).update(reviewer=self.learner)
        self.assertFalse(gateway_passed(self.learner))
        GatewayLiveCodingGrade.objects.filter(pk=e.pk).update(reviewer=self.reviewer)
        self.assertTrue(gateway_passed(self.learner))
        GatewaySupervisedSession.objects.filter(pk=e.session_id).update(phase="defence_done")
        self.assertFalse(gateway_passed(self.learner))

    def test_six_runtime_connections_and_pinned_snapshots(self):
        snapshots = lab_snapshots()
        for key in LAB_IDS:
            url = self.start(key)
            self.assertEqual(url, self.start(key))  # Replayed start resumes same attempt.
            response = self.client.get(url, HTTP_HOST=HOST)
            self.assertContains(response, 'data-python-studio')
            self.assertContains(response, 'data-python-fixture="ds201-lab-fixture"')
            self.assertContains(response, reverse("learning:python_frame"))
            self.assertIn("no-store", response["Cache-Control"])
            self.assertIn("noindex", response["X-Robots-Tag"])
            self.assertIn("frame-src 'self'", response["Content-Security-Policy"])
            row = DS201LabAttempt.objects.get(user=self.learner, lab_id=key)
            self.assertEqual(row.snapshot, snapshots[key])
            self.assertEqual(row.code, snapshots[key]["starter"])
        self.assertEqual(DS201LabAttempt.objects.count(), 6)
        self.assertEqual(self.client.post(reverse(NS+"ds201_lab_start", args=["DS201-LAB-01.01"]),
                                          {"action":"start"}, HTTP_HOST=HOST).status_code, 404)
        frame = self.client.get(reverse("learning:python_frame"), HTTP_HOST=HOST)
        self.assertEqual(frame.status_code, 200)
        self.assertIn("sandbox allow-scripts", frame["Content-Security-Policy"])
        self.assertNotIn("allow-same-origin", frame["Content-Security-Policy"])

    def test_draft_final_persistence_and_no_grade_or_legacy_writes(self):
        url = self.start()
        self.assertEqual(self.post(url).status_code, 302)
        self.assertContains(self.client.get(url, HTTP_HOST=HOST), "Findings and limitations")
        self.assertEqual(self.post(url, revision="0", code="stale").status_code, 409)
        self.assertEqual(self.post(url, revision="1", action="submit", evidence="").status_code, 400)
        self.assertEqual(self.post(url, revision="1", action="submit").status_code, 302)
        row = DS201LabAttempt.objects.get()
        self.assertEqual((row.status,row.revision,row.code,row.evidence), ("submitted",2,"print(123)","123"))
        self.assertIsNotNone(row.submitted_at)
        self.assertEqual(self.post(url, revision="2", code="overwrite").status_code, 409)
        self.assertEqual(self.post(url, revision="1", action="submit").status_code, 409)
        row.refresh_from_db()
        self.assertEqual(row.code, "print(123)")
        response = self.client.get(url, HTTP_HOST=HOST)
        self.assertContains(response, "Submitted evidence")
        self.assertNotContains(response, "data-python-studio")
        self.assertFalse(LessonSubmission.objects.exists())
        self.assertFalse(SubmissionGrade.objects.exists())
        self.assertEqual(GatewayTheoryGrade.objects.count(), 2)

    def test_other_learner_and_revoked_access(self):
        url = self.start()
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url, HTTP_HOST=HOST).status_code, 404)
        self.assertEqual(self.post(url).status_code, 404)
        self.client.force_login(self.learner)
        User_Registration_Table.objects.filter(user=self.learner).update(active_status="suspended")
        self.assertEqual(self.client.get(url, HTTP_HOST=HOST).status_code, 403)
        self.assertEqual(self.post(url).status_code, 403)

    def test_csrf_forgery_limits_and_markup_escaping(self):
        url = self.start()
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.learner)
        self.assertEqual(csrf.post(url, {"action":"save"}, HTTP_HOST=HOST).status_code, 403)
        self.assertEqual(csrf.post(reverse(NS+"ds201_lab_start", args=[LAB_IDS[1]]),
                                   {"action":"start"}, HTTP_HOST=HOST).status_code, 403)
        self.assertEqual(self.post(url, user=str(self.other.pk)).status_code, 400)
        self.assertEqual(self.post(url, status="submitted").status_code, 400)
        self.assertEqual(self.post(url, code="x"*12001).status_code, 400)
        self.assertEqual(self.post(url, evidence="a\x00b").status_code, 400)
        self.assertEqual(self.post(url, revision=["0","0"]).status_code, 400)
        self.assertEqual(self.post(url, explanation="<script>alert(1)</script>").status_code, 302)
        response = self.client.get(url, HTTP_HOST=HOST)
        self.assertContains(response, "&lt;script&gt;alert(1)&lt;/script&gt;")
        self.assertNotContains(response, "<script>alert(1)</script>")
        self.assertEqual(DS201LabAttempt.objects.get().revision, 1)


    def test_positive_csrf_and_snapshot_remains_pinned(self):
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.learner)
        index = csrf.get(self.index, HTTP_HOST=HOST)
        self.assertEqual(index.status_code, 200)
        token = csrf.cookies["csrftoken"].value
        url = reverse(NS+"ds201_lab_start", args=[LAB_IDS[0]])
        started = csrf.post(url, {"action":"start", "csrfmiddlewaretoken":token}, HTTP_HOST=HOST)
        self.assertEqual(started.status_code, 302)
        path = started["Location"]
        before = DS201LabAttempt.objects.get().snapshot
        revised = lab_snapshots()
        revised[LAB_IDS[0]]["title"] = "Future altered title"
        with patch("learning.ds201_lab_views.lab_snapshots", return_value=revised):
            self.assertEqual(csrf.post(url, {"action":"start","csrfmiddlewaretoken":token},
                                       HTTP_HOST=HOST)["Location"], path)
            self.assertContains(csrf.get(path, HTTP_HOST=HOST), before["title"])
            self.assertNotContains(csrf.get(path, HTTP_HOST=HOST), "Future altered title")
        saved = csrf.post(path, {"action":"submit","revision":"0","code":"print(1)",
                                 "explanation":"Audit","evidence":"1","csrfmiddlewaretoken":token},
                          HTTP_HOST=HOST)
        self.assertEqual(saved.status_code, 302)
        self.assertEqual(DS201LabAttempt.objects.get().snapshot, before)
        with self.settings(BIH_DS201_MODULE00_LABS_ENABLED=False):
            self.assertEqual(csrf.get(path, HTTP_HOST=HOST).status_code, 404)
