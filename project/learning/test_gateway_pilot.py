"""Exercise all pilot switches together against an isolated Django test database."""
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import TestCase, override_settings
from django.urls import reverse

from users.models import User_Registration_Table
from .models import (CDFGatewayTheoryAttempt, CDFGatewaySectionAttempt, GatewayTheoryAttempt,
                     GatewayPracticalAttempt, GatewayProjectAttempt, GatewaySupervisedSession)

HOST = "learn.beaconinnovationhub.co.za"
SECTIONS = ("theory", "practical", "project", "supervised")
FLAGS = {f"BIH_DS101_GATEWAY_{s.upper()}_ENABLED": True for s in SECTIONS}
FLAGS["BIH_CDF_GATEWAY_PILOT_ENABLED"] = True


@override_settings(ALLOWED_HOSTS=[HOST, "testserver"], BIH_PUBLIC_LEARNING_ENABLED=True,
                   BIH_CDF_GATEWAY_CREDIT_ENABLED=False, **FLAGS)
class GatewayPilot(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(username="synthetic-gateway-learner")
        User_Registration_Table.objects.create(user=user, active_status="approved", study_path="DS")
        self.client.force_login(user)
        self.cdf = reverse("learning:cdf_gateway_dashboard")
        self.ds = [reverse("public_learning:ds101_gateway_" + key) for key in SECTIONS]

    def get(self, url):
        return self.client.get(url, HTTP_HOST=HOST)

    def test_schema(self):
        out = StringIO()
        call_command("check_gateway_schema", stdout=out)
        self.assertIn("gateway tables", out.getvalue())
        with patch.object(connection.introspection, "table_names", return_value=[]):
            with self.assertRaises(CommandError):
                call_command("check_gateway_schema", stdout=out)

    def test_disabled(self):
        with override_settings(**dict.fromkeys(FLAGS, False)):
            for url in [self.cdf, *self.ds]:
                self.assertEqual(self.get(url).status_code, 404)

    def test_pilot_keeps_prerequisites_and_credit_separate(self):
        self.assertContains(self.get(self.cdf), "Eligibility")
        for url in self.ds:
            self.assertEqual(self.get(url).status_code, 403)
        workspace = reverse("public_learning:ds101_m06_competency")
        self.assertNotContains(self.get(workspace), "Final assessment sections")

    def test_qualified_get_never_starts_an_attempt(self):
        for section, url in zip(SECTIONS, self.ds):
            view = "learning.ds101_gateway_" + ("" if section == "theory" else section + "_") + "views."
            with patch(view + "participant_foundation", return_value={"passed": True}), \
                 patch(view + "module_verified", return_value=True):
                self.assertEqual(self.get(url).status_code, 200, section)
        self.assertEqual(self.get(self.cdf).status_code, 200)
        with patch("learning.cdf_gateway_views.eligibility", return_value={"eligible": True}):
            for section in "BCD":
                entry = reverse("learning:cdf_section_entry", args=[section])
                self.assertEqual(self.get(entry).status_code, 200)
            self.assertEqual(self.get(reverse("learning:cdf_gateway_theory")).status_code, 200)
        for model in (CDFGatewayTheoryAttempt, CDFGatewaySectionAttempt, GatewayTheoryAttempt,
                      GatewayPracticalAttempt, GatewayProjectAttempt, GatewaySupervisedSession):
            self.assertFalse(model.objects.exists())

    def test_final_workspace_only_lists_released_sections(self):
        from .ds101_competency import catalogue, practice_version
        from .models import FoundationPracticeAttempt
        revision, bank = catalogue(6)
        total = len(bank["questions"])
        FoundationPracticeAttempt.objects.create(
            user=get_user_model().objects.get(username="synthetic-gateway-learner"),
            version=practice_version(revision, 6), unit="module-06",
            answers={}, correct=total, total=total)
        with patch("learning.ds101_competency.participant_foundation", return_value={"passed": True}), \
             patch("learning.ds101_competency.module_verified", return_value=True), \
             patch("learning.ds101_competency.passed", return_value=True), \
             override_settings(BIH_DS101_GATEWAY_PROJECT_ENABLED=False):
            page = self.get(reverse("public_learning:ds101_m06_competency"))
            for section, url in zip(SECTIONS, self.ds):
                if section == "project":
                    self.assertNotContains(page, url)
                else:
                    self.assertContains(page, url)
