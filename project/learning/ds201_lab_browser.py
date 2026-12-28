"""Opt-in real-browser QA for six DS201 laboratory connections, no production URLs."""
import os
from unittest.mock import patch

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings
from django.urls import reverse
from playwright.sync_api import sync_playwright, expect

from .ds201_lab_pilot import LAB_IDS
from .models import DS201LabAttempt
from .test_ds201_lab_pilot import user_with_profile, NS
from .test_ds201_staging_acceptance import seed_qualified
from .prerequisites import participant_foundation
from .ds101_competency import module_verified
from django.contrib.auth import get_user_model


@override_settings(ALLOWED_HOSTS=["localhost", "127.0.0.1"],
                   BIH_PUBLIC_LEARNING_ENABLED=True, BIH_DS201_MODULE00_LABS_ENABLED=True)
class DS201LabBrowserSmoke(StaticLiveServerTestCase):
    def test_six_isolated_runtime_execution_and_evidence(self):
        user = user_with_profile("ds201-browser")
        reviewer = get_user_model().objects.create_user(username="ds201-browser-reviewer")
        seed_qualified(user, reviewer)
        self.assertTrue(participant_foundation(user)["passed"])
        self.assertTrue(all(module_verified(user, n) for n in range(1, 7)))
        self.client.force_login(user)
        markers = ("Are experienced", "Population size: 12", "deadline_met True bool",
                   "Groups:", "Voluntary mentorship", "Record count: 12")
        opts = {"headless": True}
        if os.environ.get("BIH_TEST_CHROMIUM"):
            opts["executable_path"] = os.environ["BIH_TEST_CHROMIUM"]
        with patch("users.learning_library.LEARNING_HOST", "localhost"), \
             override_settings(BIH_DS201_MODULE00_PILOT_USER_IDS=str(user.pk)), \
             sync_playwright() as p:
            browser = p.chromium.launch(**opts)
            context = browser.new_context(viewport={"width": 390, "height": 844})
            context.add_cookies([{"name": k, "value": m.value, "url": self.live_server_url}
                                 for k, m in self.client.cookies.items()])
            page = context.new_page()
            diagnostics = []
            page.on("pageerror", lambda error: diagnostics.append(str(error)))
            page.on("requestfailed", lambda request: diagnostics.append(
                f"{request.url}: {request.failure}"))
            index = self.live_server_url + reverse(NS+"ds201_lab_index")
            for key, marker in zip(LAB_IDS, markers):
                page.goto(index)
                card = page.locator(".ds201-lab-card").filter(has_text=key)
                card.get_by_role("button", name="Start laboratory").click()
                panel = page.locator("[data-python-studio]")
                expect(panel).to_be_visible()
                # The visible laboratory panel and editor must fit the mobile viewport.
                self.assertTrue(panel.evaluate("(node) => node.getBoundingClientRect().width <= window.innerWidth + 1"))
                panel.locator("[data-python-run]").click()
                try:
                    expect(panel.locator("[data-python-output]")).to_contain_text(marker, timeout=190000)
                except AssertionError as exc:
                    self.fail(f"{key}: {exc}\n{panel.inner_text()[-1500:]}\n{diagnostics[-15:]}")
                expect(panel.locator("[data-python-status]")).to_contain_text("Execution finished", timeout=190000)
                frame = panel.locator("iframe")
                expect(frame).to_have_attribute("sandbox", "allow-scripts")
                output = panel.locator("[data-python-output]").inner_text()
                if key == LAB_IDS[1]:
                    # A synthetic function implementation exercises fixture scope
                    # inside the actual browser test harness, not a lab solution.
                    page.locator("#ds201-lab-code").fill(
                        "assert len(fixture['population']) == 12\n"
                        "def sample_mean(values, indices):\n"
                        "    return sum(values[i-1] for i in indices)/len(indices)")
                    panel.locator("[data-python-test]").click()
                    expect(panel.locator("[data-python-results]")).to_contain_text("2 / 2 passed", timeout=190000)
                    output += "\n" + panel.locator("[data-python-results]").inner_text()
                if key == LAB_IDS[3]:
                    page.locator("#ds201-lab-code").fill(
                        "import pandas as pd\nimport matplotlib\nmatplotlib.use('Agg')\n"
                        "import matplotlib.pyplot as plt\n"
                        "toy = pd.DataFrame({'x':[1,2], 'y':[3,4]})\n"
                        "print('toy rows', len(toy))\nplt.plot(toy['x'],toy['y'])")
                    panel.locator("[data-python-plot]").click()
                    expect(panel.locator("[data-python-plot-output] img")).to_be_visible(timeout=190000)
                    output += "\n" + panel.locator("[data-python-output]").inner_text()
                page.locator("#ds201-lab-explanation").fill("Synthetic browser QA: fixture inspection")
                page.locator("#ds201-lab-evidence").fill(output)
                page.get_by_role("button", name="Save draft").click()
                page.reload()
                expect(page.locator("#ds201-lab-evidence")).to_have_value(output)
                page.get_by_role("button", name="Submit final evidence (locks record)").click()
                expect(page.get_by_role("heading", name="Submitted evidence")).to_be_visible()
                expect(page.locator("[data-python-studio]")).to_have_count(0)
                print("DS201 BROWSER PASS:", key, flush=True)
            browser.close()
        self.assertEqual(DS201LabAttempt.objects.filter(user=user, status="submitted").count(), 6)
