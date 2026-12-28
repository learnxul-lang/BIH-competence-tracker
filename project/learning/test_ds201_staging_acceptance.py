"""DS201 isolated staging acceptance: actual prerequisite DB records, no access mocks.

Synthetic accounts only, created and rolled back by Django's test database.
Never run a fixture-loader or qualification seeder against a live service.
"""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from . import foundation_v3 as cdf
from .cdf_gateway import VERSION as CDF_GATEWAY_VERSION
from .ds101_competency import catalogue, module_verified, practice_version
from .ds201_lab_pilot import LAB_IDS
from .models import (CDFGatewaySectionAttempt, CDFGatewaySectionGrade,
                     CDFGatewayTheoryAttempt, CDFGatewayTheoryGrade,
                     DS201LabAttempt, FoundationPracticeAttempt, LessonSubmission,
                     SubmissionGrade)
from .prerequisites import participant_foundation
from .test_ds201_lab_pilot import HOST, NS, official_results, user_with_profile


def reviewed_submission(user, reviewer, lesson, revision, key):
    record = LessonSubmission.objects.create(
        user=user, lesson_key=lesson, revision=revision, activity_key=key,
        activity_title="Synthetic acceptance activity", lesson_title="Synthetic acceptance curriculum",
        answer="Synthetic reviewed evidence", status="submitted", submitted_at=timezone.now())
    SubmissionGrade.objects.create(
        submission=record, grader=reviewer, practical=55, defence=25, documentation=9,
        feedback="Synthetic test review only")
    return record


def seed_cdf_core(user, reviewer, include_capstone=True):
    for unit in cdf.units():
        if not include_capstone and unit["kind"] == "capstone":
            continue
        if unit["kind"] == "lab":
            count = len(unit["questions"])
            assert count > 0
            FoundationPracticeAttempt.objects.create(
                user=user, version=cdf.VERSION, unit=unit["key"], correct=count, total=count)
        reviewed_submission(user, reviewer, cdf.LESSON_KEY, cdf.REVISION,
                            cdf.activity_key(unit["key"], 1))


def seed_cdf_gateway(user, reviewer):
    now = timezone.now()
    common = dict(user=user, version=CDF_GATEWAY_VERSION, status="submitted",
                  started_at=now-timedelta(minutes=10), deadline=now+timedelta(minutes=30),
                  submitted_at=now)
    theory = CDFGatewayTheoryAttempt.objects.create(**common, questions=[], reviewer_rubric=[])
    CDFGatewayTheoryGrade.objects.create(attempt=theory, reviewer=reviewer, marks={},
                                         total=18, feedback="Synthetic test")
    for section, total in (("B", 30), ("C", 26), ("D", 13)):
        extra = {"supervisor": reviewer, "scheduled_at": now} if section == "D" else {}
        attempt = CDFGatewaySectionAttempt.objects.create(**common, section=section, **extra)
        CDFGatewaySectionGrade.objects.create(attempt=attempt, reviewer=reviewer, marks={},
                                              verification={}, total=total, feedback="Synthetic test")


def seed_ds101_modules(user, reviewer):
    for module in range(1, 7):
        revision, bank = catalogue(module)
        count = len(bank["questions"])
        FoundationPracticeAttempt.objects.create(
            user=user, version=practice_version(revision, module), unit=f"module-{module:02}",
            correct=count, total=count)
        for key in [lab["id"] for lab in bank["labs"]] + ["assessment"]:
            reviewed_submission(user, reviewer, f"ds101-module-{module:02}", revision, f"{key}-1")


def seed_qualified(user, reviewer):
    seed_cdf_core(user, reviewer)
    seed_ds101_modules(user, reviewer)
    official_results(user, reviewer)


@override_settings(ALLOWED_HOSTS=[HOST, "testserver"], BIH_PUBLIC_LEARNING_ENABLED=True,
                   BIH_DS201_MODULE00_LABS_ENABLED=True, BIH_CDF_GATEWAY_CREDIT_ENABLED=False)
class StagingAcceptance(TestCase):
    def setUp(self):
        self.user = user_with_profile("ds201-staging-qualified")
        self.other = user_with_profile("ds201-staging-other")
        self.reviewer = get_user_model().objects.create_user(username="ds201-staging-reviewer")
        self.client.force_login(self.user)
        cohort = self.settings(BIH_DS201_MODULE00_PILOT_USER_IDS=str(self.user.pk))
        cohort.enable()
        self.addCleanup(cohort.disable)
        self.index = reverse(NS + "ds201_lab_index")

    def get(self, url):
        return self.client.get(url, HTTP_HOST=HOST)

    def post(self, url, data):
        return self.client.post(url, data, HTTP_HOST=HOST)

    def test_cdf_module_and_gateway_gate_without_mocks(self):
        self.assertFalse(participant_foundation(self.user)["passed"])
        self.assertEqual(self.get(self.index).status_code, 403)
        seed_cdf_core(self.user, self.reviewer)
        self.assertTrue(participant_foundation(self.user)["passed"])
        self.assertEqual(self.get(self.index).status_code, 403)
        seed_ds101_modules(self.user, self.reviewer)
        self.assertTrue(all(module_verified(self.user, n) for n in range(1, 7)))
        self.assertEqual(self.get(self.index).status_code, 403)
        official_results(self.user, self.reviewer)
        self.assertEqual(self.get(self.index).status_code, 200)
        # A missing or insufficient official result in EACH module denies admission.
        for module in range(1, 7):
            grade = SubmissionGrade.objects.get(submission__user=self.user,
                submission__lesson_key=f"ds101-module-{module:02}", submission__activity_key="assessment-1")
            SubmissionGrade.objects.filter(pk=grade.pk).update(practical=20)
            self.assertFalse(module_verified(self.user, module))
            self.assertEqual(self.get(self.index).status_code, 403)
            SubmissionGrade.objects.filter(pk=grade.pk).update(practical=55)
        self.assertEqual(self.get(self.index).status_code, 200)
        self.assertFalse(DS201LabAttempt.objects.exists())

    def test_cdf_gateway_credit_and_prerequisite_revocation(self):
        # The alternate, versioned independent CDF gateway must NOT confer
        # admission until its credit flag and verified core prerequisites agree.
        seed_cdf_core(self.user, self.reviewer, include_capstone=False)
        seed_cdf_gateway(self.user, self.reviewer)
        seed_ds101_modules(self.user, self.reviewer)
        official_results(self.user, self.reviewer)
        self.assertEqual(self.get(self.index).status_code, 403)
        with self.settings(BIH_CDF_GATEWAY_CREDIT_ENABLED=True):
            self.assertTrue(participant_foundation(self.user)["gateway_passed"])
            self.assertEqual(self.get(self.index).status_code, 200)
            row = FoundationPracticeAttempt.objects.get(
                user=self.user, version=cdf.VERSION, unit="lab-01")
            row.correct = 0
            row.save(update_fields=["correct"])
            self.assertFalse(participant_foundation(self.user)["passed"])
            self.assertEqual(self.get(self.index).status_code, 403)

    def test_controlled_cohort_six_labs_and_kill_switch_preserves_evidence(self):
        seed_qualified(self.user, self.reviewer)
        seed_qualified(self.other, self.reviewer)
        grade_count = SubmissionGrade.objects.count()
        links = []
        for key in LAB_IDS:
            start = reverse(NS+"ds201_lab_start", args=[key])
            response = self.post(start, {"action":"start"})
            self.assertEqual(response.status_code, 302)
            path = response["Location"]
            links.append(path)
            evidence = {"code":"print(123)", "explanation":"Synthetic acceptance QA", "evidence":"123"}
            self.assertEqual(self.post(path, {**evidence, "action":"save", "revision":"0"}).status_code, 302)
            self.assertEqual(self.post(path, {**evidence, "action":"submit", "revision":"1"}).status_code, 302)
            self.assertContains(self.get(path), "Submitted evidence")
            self.assertEqual(self.post(path, {**evidence, "action":"save", "revision":"2"}).status_code, 409)
        self.assertEqual(DS201LabAttempt.objects.filter(user=self.user, status="submitted").count(), 6)
        evidence_before = list(DS201LabAttempt.objects.filter(user=self.user).order_by("pk")
                               .values_list("pk", "status", "revision", "code", "explanation", "evidence"))
        self.client.force_login(self.other)
        # Qualified but uninvited participants cannot start or read anything.
        self.assertEqual(self.get(self.index).status_code, 403)
        self.assertEqual(self.get(links[0]).status_code, 403)
        with self.settings(BIH_DS201_MODULE00_PILOT_USER_IDS=f"{self.user.pk},{self.other.pk}"):
            self.assertEqual(self.get(self.index).status_code, 200)
            self.assertEqual(self.get(links[0]).status_code, 404)
        self.client.force_login(self.user)
        for value in ("", "*", f"{self.user.pk},bogus", f"{self.user.pk},", "0"):
            with self.settings(BIH_DS201_MODULE00_PILOT_USER_IDS=value):
                self.assertEqual(self.get(self.index).status_code, 403)
        with self.settings(BIH_DS201_MODULE00_LABS_ENABLED=False):
            self.assertEqual(self.get(self.index).status_code, 404)
            self.assertEqual(self.get(links[0]).status_code, 404)
            self.assertEqual(self.post(reverse(NS+"ds201_lab_start",args=[LAB_IDS[0]]),
                                      {"action":"start"}).status_code, 404)
        self.assertEqual(self.get(links[0]).status_code, 200)
        self.assertEqual(evidence_before, list(DS201LabAttempt.objects.filter(user=self.user).order_by("pk")
            .values_list("pk", "status", "revision", "code", "explanation", "evidence")))
        self.assertEqual(SubmissionGrade.objects.count(), grade_count)
        self.assertEqual(self.post(reverse(NS+"ds201_lab_start", args=["DS201-LAB-01.01"]),
                                  {"action":"start"}).status_code, 404)
