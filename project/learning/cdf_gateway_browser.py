"""Run the CDF pilot against a disposable local database and synthetic user."""
from unittest.mock import patch
from urllib.parse import urlsplit

from django.contrib.auth import get_user_model
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright

from users.models import User_Registration_Table
from .models import CDFGatewaySectionAttempt


HOST = "learn.beaconinnovationhub.co.za"


@override_settings(ALLOWED_HOSTS=[HOST, "localhost", "127.0.0.1"],
                   BIH_PUBLIC_LEARNING_ENABLED=True, BIH_CDF_GATEWAY_PILOT_ENABLED=True,
                   BIH_CDF_GATEWAY_CREDIT_ENABLED=False)
class CDFGatewayBrowser(StaticLiveServerTestCase):
    def test_practical_python_and_resume(self):
        origin = f"http://{HOST}:{urlsplit(self.live_server_url).port}"
        user = get_user_model().objects.create_user(username="cdf-pilot-browser")
        User_Registration_Table.objects.create(user=user, active_status="approved", study_path="DS")
        self.client.force_login(user)
        with patch("learning.cdf_gateway_views.eligibility", return_value={
            "eligible": True, "mastered": 34, "labs_passed": 34, "phases_passed": 6,
        }), sync_playwright() as pw:
            browser = pw.chromium.launch(args=[
                f"--host-resolver-rules=MAP {HOST} 127.0.0.1",
                f"--proxy-bypass-list={HOST};localhost;127.0.0.1",
                f"--unsafely-treat-insecure-origin-as-secure={origin}",
            ])
            context = browser.new_context(viewport={"width": 390, "height": 844})
            context.add_cookies([{"name": k, "value": v.value, "url": origin}
                                 for k, v in self.client.cookies.items()])
            page = context.new_page()
            page.goto(origin + reverse("learning:cdf_gateway_dashboard"))
            page.get_by_role("link", name="Open section B").click()
            expect(page.get_by_role("button", name="Start examination")).to_be_visible()
            page.get_by_role("button", name="Start examination").click()
            panel = page.locator("[data-python-studio]").first
            page.locator('textarea[name$="_code"]').first.fill("print(17 * 19)")
            panel.locator("[data-python-run]").click()
            expect(panel.locator("[data-python-output]")).to_contain_text("323", timeout=190000)
            attempt_url = page.url
            page.goto(origin + reverse("learning:cdf_section_entry", args=["B"]))
            expect(page).to_have_url(attempt_url)
            browser.close()
        attempt = CDFGatewaySectionAttempt.objects.get(user=user, section="B")
        self.assertEqual(attempt_url, origin + reverse("learning:cdf_section_attempt", args=[attempt.pk]))
        self.assertEqual(CDFGatewaySectionAttempt.objects.count(), 1)
