from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from .models import User_Registration_Table

class AccessTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="member@example.org", password="Strong-test-pass-942!")
        self.profile = User_Registration_Table.objects.create(user=self.user, github_url="https://github.com/example")

    def test_default_pending(self):
        self.assertEqual(self.profile.active_status, "pending")

    def test_pending_cannot_access_dashboard(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("dashboard:participant")).status_code, 403)

    def test_approved_can_access_dashboard_and_logout(self):
        self.profile.active_status = "approved"
        self.profile.save()
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("dashboard:participant")).status_code, 200)
        self.assertEqual(self.client.get(reverse("users:logout")).status_code, 405)
        self.client.post(reverse("users:logout"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_revocation_blocks_existing_session(self):
        self.profile.active_status = "approved"
        self.profile.save()
        self.client.force_login(self.user)
        self.profile.active_status = "suspended"
        self.profile.save()
        self.assertEqual(self.client.get(reverse("learning:content_list")).status_code, 403)

    def test_missing_profile_login_does_not_crash(self):
        User.objects.create_user(username="other@example.org", password="Strong-test-pass-942!")
        response = self.client.post(reverse("users:login"), {"email": "other@example.org", "password": "Strong-test-pass-942!"})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_invalid_registration_does_not_crash(self):
        response = self.client.post(reverse("users:register"), {"email": "not-an-email"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.count(), 1)

    def test_nonstaff_cannot_access_admin_dashboard(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("dashboard:admin_dashboard")).status_code, 403)

    def test_anonymous_redirect(self):
        self.assertEqual(self.client.get(reverse("dashboard:participant")).status_code, 302)

    def test_csrf_required_for_logout(self):
        from django.test import Client
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post(reverse("users:logout")).status_code, 403)

from django.core import mail
from django.test import override_settings
from .models import AuthAuditEvent, RoleGrant


class IdentityLifecycleTests(TestCase):
    password = "Ridge!7-Cobalt-Tree-92"

    def setUp(self):
        self.root = User.objects.create_superuser(username="root", email="root@example.org", password=self.password)
        self.admin = User.objects.create_user(username="manager@example.org", email="manager@example.org", password=self.password)
        RoleGrant.objects.create(user=self.admin, role="administrator")
        self.member = User.objects.create_user(username="member@example.org", email="member@example.org", password=self.password)
        self.profile = User_Registration_Table.objects.create(user=self.member, full_name="Demo Member", github_url="https://github.com/demo")

    def test_registration_normalizes_and_cannot_grant_role(self):
        response = self.client.post(reverse("users:register"), {
            "full_name": "New Member", "email": "NEW@EXAMPLE.ORG", "cellphone": "+27821234567",
            "study_path": "CLOUD", "level": "BGR", "github_url": "https://github.com/example",
            "password1": self.password, "password2": self.password, "role": "administrator", "is_staff": "true",
            "active_status": "approved",
        })
        self.assertEqual(response.status_code, 201)
        user = User.objects.get(username="new@example.org")
        self.assertFalse(user.is_staff)
        self.assertEqual(user.user_registration_table.active_status, "pending")
        self.assertFalse(user.bih_roles.exists())
        self.assertTrue(AuthAuditEvent.objects.filter(action="registered", subject=user).exists())

    def test_approval_transition_and_audit(self):
        self.client.force_login(self.admin)
        url = reverse("dashboard:approve_participant", args=[self.profile.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.post(url, {"status": "suspended"})
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.active_status, "pending")
        self.client.post(url, {"status": "approved"})
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.active_status, "approved")
        self.assertTrue(AuthAuditEvent.objects.filter(action="approval_changed", actor=self.admin, subject=self.member, detail="pending->approved").exists())

    def test_admin_cannot_self_approve(self):
        profile = User_Registration_Table.objects.create(user=self.admin)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(reverse("dashboard:approve_participant", args=[profile.pk]), {"status": "approved"}).status_code, 403)

    def test_admin_cannot_grant_roles_or_disable_accounts(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(reverse("dashboard:role", args=[self.member.pk]), {"role": "administrator", "action": "grant"}).status_code, 403)
        self.assertEqual(self.client.post(reverse("dashboard:account_active", args=[self.member.pk]), {"action": "disable"}).status_code, 403)

    def test_superuser_grants_multiple_roles_and_revokes_live_access(self):
        self.profile.active_status = "approved"
        self.profile.save()
        self.client.force_login(self.root)
        url = reverse("dashboard:role", args=[self.member.pk])
        for role in ("administrator", "assessor"):
            self.assertEqual(self.client.post(url, {"role": role, "action": "grant"}).status_code, 302)
        self.assertEqual(self.member.bih_roles.count(), 2)
        self.client.force_login(self.member)
        for route in ("dashboard:participant", "dashboard:admin_dashboard", "dashboard:assessor", "users:workspace"):
            self.assertEqual(self.client.get(reverse(route)).status_code, 200)
        self.assertEqual(self.client.get(reverse("dashboard:accounts")).status_code, 403)
        RoleGrant.objects.filter(user=self.member, role="assessor").delete()
        self.assertEqual(self.client.get(reverse("dashboard:assessor")).status_code, 403)
        self.assertEqual(self.client.get(reverse("dashboard:participant")).status_code, 200)

    def test_assessor_cannot_read_admin_or_audit(self):
        RoleGrant.objects.create(user=self.member, role="assessor")
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(reverse("dashboard:assessor")).status_code, 200)
        self.assertEqual(self.client.get(reverse("dashboard:admin_dashboard")).status_code, 403)
        self.assertEqual(self.client.get(reverse("dashboard:audit")).status_code, 403)
        self.assertEqual(self.client.get(reverse("dashboard:participant")).status_code, 403)

    def test_global_disable_blocks_existing_session(self):
        RoleGrant.objects.create(user=self.member, role="assessor")
        from django.test import Client
        other = Client()
        other.force_login(self.member)
        self.client.force_login(self.root)
        self.client.post(reverse("dashboard:account_active", args=[self.member.pk]), {"action": "disable"})
        self.assertEqual(other.get(reverse("dashboard:assessor")).status_code, 302)
        self.assertTrue(AuthAuditEvent.objects.filter(action="account_disabled", actor=self.root, subject=self.member).exists())

    def test_superuser_cannot_disable_self(self):
        self.client.force_login(self.root)
        self.assertEqual(self.client.post(reverse("dashboard:account_active", args=[self.root.pk]), {"action": "disable"}).status_code, 403)

    def test_pending_login_does_not_open_session(self):
        response = self.client.post(reverse("users:login"), {"email": "MEMBER@EXAMPLE.ORG", "password": self.password})
        self.assertEqual(response.status_code, 403)
        self.assertNotIn("_auth_user_id", self.client.session)

    @override_settings(BIH_AUTH_ACCOUNT_LIMIT=2)
    def test_login_throttle_and_generic_failure(self):
        url = reverse("users:login")
        for _ in range(2):
            response = self.client.post(url, {"email": "missing@example.org", "password": "wrong"})
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, "Invalid credentials or account unavailable.")
        response = self.client.post(url, {"email": "MISSING@EXAMPLE.ORG", "password": "wrong"})
        self.assertEqual(response.status_code, 429)

    @override_settings(BIH_RESET_EMAIL_ENABLED=True, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_password_reset_link_changes_password_and_audits(self):
        response = self.client.post(reverse("users:password_reset"), {"email": self.member.email})
        self.assertRedirects(response, reverse("users:password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)
        from urllib.parse import urlsplit
        link = next(line for line in mail.outbox[0].body.splitlines() if line.startswith("http"))
        path = urlsplit(link).path
        response = self.client.get(path)
        self.assertEqual(response.status_code, 302)
        new = "New-River!871-Diamond"
        response = self.client.post(response.url, {"new_password1": new, "new_password2": new})
        self.assertRedirects(response, reverse("users:password_reset_complete"))
        self.member.refresh_from_db()
        self.assertTrue(self.member.check_password(new))
        self.assertTrue(AuthAuditEvent.objects.filter(action="password_reset_completed", subject=self.member).exists())
        self.assertEqual(self.client.get(path).status_code, 200)

    @override_settings(BIH_RESET_EMAIL_ENABLED=True, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_unknown_and_duplicate_recovery_addresses_do_not_send(self):
        User.objects.create_user(username="duplicate", email=self.member.email, password=self.password)
        for address in ("unknown@example.org", self.member.email):
            response = self.client.post(reverse("users:password_reset"), {"email": address})
            self.assertRedirects(response, reverse("users:password_reset_done"))
        self.assertEqual(len(mail.outbox), 0)

    def test_public_pages_render(self):
        for route in ("users:home", "users:login", "users:register", "users:password_reset"):
            self.assertEqual(self.client.get(reverse(route)).status_code, 200)


class HomepageDesignTests(TestCase):
    def test_public_homepage_shows_brand_journey_and_entry_links(self):
        from django.contrib.staticfiles import finders
        response = self.client.get(reverse("users:home"))
        self.assertEqual(response.status_code, 200)
        for text in ("BIH Competence Tracker", "Your competence journey", "Demonstration",
                     "Practice", "Competence", "Real-world software", "Experience over theory",
                     "Ecosystem access", "Sign in", "Register", "bih-homepage"):
            self.assertContains(response, text)
        self.assertContains(response, 'href="%s"' % reverse("users:login"))
        self.assertContains(response, 'href="%s"' % reverse("users:register"))
        self.assertNotContains(response, "Open workspace")
        for asset in ("images/bih-logo.svg", "css/homepage.css"):
            self.assertIsNotNone(finders.find(asset))

    def test_signed_in_homepage_preserves_workspace_and_logout(self):
        user = User.objects.create_user(username="homepage-member")
        self.client.force_login(user)
        response = self.client.get(reverse("users:home"))
        self.assertContains(response, "Open workspace")
        self.assertContains(response, 'href="%s"' % reverse("users:workspace"))
        self.assertContains(response, 'action="%s"' % reverse("users:logout"))
        self.assertNotContains(response, "Sign in")
        self.assertNotContains(response, 'href="%s"' % reverse("users:register"))

    def test_decorative_particle_background_has_static_fallback_and_pause_control(self):
        from django.contrib.staticfiles import finders
        response = self.client.get(reverse("users:home"))
        self.assertContains(response, 'data-bih-particle-hero')
        self.assertContains(response, 'data-bih-particles aria-hidden="true" hidden')
        self.assertContains(response, 'type="button" data-bih-motion hidden>Pause animation')
        self.assertContains(response, 'class="bih-hero-logo"')
        self.assertContains(response, 'js/bih-particles.js')
        self.assertIsNotNone(finders.find("js/bih-particles.js"))
        for route in ("users:login", "users:register"):
            other = self.client.get(reverse(route))
            self.assertNotContains(other, "data-bih-particles")
            self.assertNotContains(other, "js/bih-particles.js")

    def test_shared_tech_motion_is_separate_from_homepage_loop(self):
        from django.contrib.staticfiles import finders
        home = self.client.get(reverse("users:home"))
        self.assertNotContains(home, "js/tech-motion.js")
        self.assertNotContains(home, "data-tech-toggle")
        for route in ("users:login", "users:register", "users:password_reset"):
            response = self.client.get(reverse(route))
            self.assertContains(response, "js/tech-motion.js")
            self.assertContains(response, "css/tech-motion.css")
            self.assertContains(response, 'data-tech-toggle aria-pressed="false"')
            self.assertNotContains(response, "js/bih-particles.js")
        for asset in ("js/tech-motion.js", "css/tech-motion.css"):
            self.assertIsNotNone(finders.find(asset))

    def test_login_page_does_not_load_homepage_styles(self):
        response = self.client.get(reverse("users:login"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "css/homepage.css")
        self.assertNotContains(response, 'class="bih-homepage"')


class MinimalistLoginTests(TestCase):
    def test_login_brand_assets_navigation_and_accessible_controls(self):
        from django.contrib.staticfiles import finders
        response = self.client.get(reverse("users:login"))
        self.assertEqual(response.status_code, 200)
        for text in ("Welcome back", "Email or username", "Forgot password?",
                     "Create an account", "bih-login-page", "bih-password-toggle",
                     'aria-label="Show password"', 'aria-controls="id_password"',
                     'autocomplete="username"', 'autocomplete="current-password"',
                     'name="csrfmiddlewaretoken"', 'type="password"'):
            self.assertContains(response, text)
        for route in ("users:home", "users:register", "users:password_reset"):
            self.assertContains(response, 'href="%s"' % reverse(route))
        for asset in ("images/bih-logo.svg", "css/login.css", "js/login.js"):
            self.assertIsNotNone(finders.find(asset))
            self.assertContains(response, asset)

    def test_empty_fields_report_validation_errors(self):
        response = self.client.post(reverse("users:login"), {})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "This field is required.", count=2)
        self.assertContains(response, 'aria-invalid="true"', count=2)

    def test_login_preserves_csrf_enforcement(self):
        from django.test import Client
        response = Client(enforce_csrf_checks=True).post(reverse("users:login"), {
            "email": "example", "password": "invalid",
        })
        self.assertEqual(response.status_code, 403)

    def test_username_login_remains_supported(self):
        User.objects.create_superuser(username="local-admin", email="admin@example.org",
                                      password="Strong-local-test!123")
        response = self.client.post(reverse("users:login"), {
            "email": "local-admin", "password": "Strong-local-test!123",
        })
        self.assertRedirects(response, reverse("dashboard:admin_dashboard"), fetch_redirect_response=False)

    def test_login_assets_are_not_loaded_on_homepage(self):
        response = self.client.get(reverse("users:home"))
        self.assertNotContains(response, "css/login.css")
        self.assertNotContains(response, "js/login.js")
        self.assertNotContains(response, 'class="bih-login-page"')


class CareerFirstRegistrationTests(TestCase):
    def test_registration_renders_four_stages_and_all_existing_choices(self):
        from django.contrib.staticfiles import finders
        from .forms import User_Registration_Form
        response = self.client.get(reverse("users:register"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'class="bih-registration-page"')
        self.assertContains(response, 'data-step="0"')
        self.assertContains(response, "Choose your path")
        for i in range(1, 4):
            self.assertContains(response, 'data-step="%s"' % i)
        for code, label in User_Registration_Form.STUDY_CHOICES + User_Registration_Form.LEVELS:
            self.assertContains(response, 'value="%s"' % code)
            self.assertContains(response, label.replace("&", "&amp;"))
        for field in ("full_name", "email", "cellphone", "study_path", "level",
                      "github_url", "password1", "password2"):
            self.assertContains(response, 'name="%s"' % field)
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        self.assertContains(response, 'autocomplete="new-password"', count=2)
        self.assertContains(response, 'id="reg-submit"')
        self.assertContains(response, "Administrator approval")
        for asset in ("images/bih-logo.svg", "css/registration.css", "js/registration.js"):
            self.assertIsNotNone(finders.find(asset))
            self.assertContains(response, asset)

    def registration_data(self):
        return {
            "full_name": "Career Member", "email": "career@example.org",
            "cellphone": "+27821234567", "study_path": "CLOUD", "level": "BGR",
            "github_url": "https://github.com/example",
            "password1": "Ridge!7-Cobalt-Tree-92", "password2": "Ridge!7-Cobalt-Tree-92",
        }

    def test_native_registration_post_still_creates_pending_participant(self):
        data = self.registration_data()
        data.update({"active_status": "approved", "role": "administrator"})
        response = self.client.post(reverse("users:register"), data)
        self.assertEqual(response.status_code, 201)
        member = User.objects.get(username=data["email"])
        self.assertEqual(member.user_registration_table.active_status, "pending")
        self.assertFalse(member.bih_roles.exists())
        self.assertTrue(member.check_password(data["password1"]))

    def test_invalid_post_retains_nonsecret_fields_and_marks_error_stages(self):
        data = self.registration_data()
        data.update({"github_url": "https://github.com/example/repository",
                     "password2": "Mismatched-Secret!123"})
        response = self.client.post(reverse("users:register"), data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-step="2" data-has-errors="true"')
        self.assertContains(response, 'data-step="3" data-has-errors="true"')
        self.assertContains(response, 'value="Career Member"')
        self.assertContains(response, 'value="career@example.org"')
        self.assertContains(response, "Passwords do not match.")
        self.assertNotContains(response, data["password1"])
        self.assertNotContains(response, data["password2"])
        self.assertFalse(User.objects.filter(username=data["email"]).exists())

    def test_registration_does_not_bypass_csrf(self):
        from django.test import Client
        response = Client(enforce_csrf_checks=True).post(
            reverse("users:register"), self.registration_data())
        self.assertEqual(response.status_code, 403)

    def test_registration_assets_are_isolated(self):
        for route in ("users:home", "users:login"):
            response = self.client.get(reverse(route))
            self.assertNotContains(response, "css/registration.css")
            self.assertNotContains(response, "js/registration.js")


class ParticipantStatusDashboardTests(TestCase):
    password = "Status!7-Cobalt-Tree-92"

    def setUp(self):
        self.member = User.objects.create_user(username="status@example.org",
                                               email="status@example.org",
                                               password=self.password)
        self.profile = User_Registration_Table.objects.create(
            user=self.member, full_name="Status Member", cellphone="+27821234567",
            study_path="CLOUD", level="BGR", github_url="https://github.com/statusmember")

    def sign_in(self, password=None):
        return self.client.post(reverse("users:login"), {
            "email": self.member.username, "password": password or self.password})

    def test_denied_login_shows_only_own_profile_and_correct_status(self):
        other = User.objects.create_user(username="other-status@example.org")
        User_Registration_Table.objects.create(user=other, full_name="Unrelated Participant")
        for state, title in (("pending", "Pending approval"),
                             ("rejected", "Application not approved"),
                             ("suspended", "Account suspended")):
            with self.subTest(state=state):
                self.profile.active_status = state
                self.profile.save(update_fields=["active_status"])
                response = self.sign_in()
                self.assertContains(response, title, status_code=403)
                self.assertContains(response, "Status Member", status_code=403)
                self.assertContains(response, "Cloud &amp; DevOps", status_code=403)
                self.assertContains(response, "Beginner", status_code=403)
                self.assertContains(response, "Locked", status_code=403)
                self.assertContains(response, "Application journey", status_code=403)
                self.assertContains(response, "bih-status-pill--" + state, status_code=403)
                self.assertContains(response, "css/account-status.css", status_code=403)
                self.assertContains(response, "images/bih-logo.svg", status_code=403)
                self.assertNotContains(response, self.member.email, status_code=403)
                self.assertNotContains(response, self.profile.cellphone, status_code=403)
                self.assertNotContains(response, "Unrelated Participant", status_code=403)
                self.assertNotContains(response, "Your participant account has been created successfully.", status_code=403)
                self.assertNotIn("_auth_user_id", self.client.session)
                self.assertIn("no-store", response.headers["Cache-Control"])
                self.assertIn("private", response.headers["Cache-Control"])
                if state == "pending":
                    self.assertContains(response, "While you wait", status_code=403)
                else:
                    self.assertNotContains(response, "While you wait", status_code=403)
        self.assertEqual(self.client.get(reverse("dashboard:participant")).status_code, 302)

    def test_approved_member_signs_in_directly_to_learning(self):
        self.profile.active_status = "approved"
        self.profile.save(update_fields=["active_status"])
        response = self.sign_in()
        self.assertRedirects(response, reverse("dashboard:participant"), fetch_redirect_response=False)
        self.assertIn("_auth_user_id", self.client.session)

    def test_wrong_password_does_not_expose_status_or_profile(self):
        response = self.sign_in("WrongPassword!123")
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Status Member")
        self.assertNotContains(response, "bih-status-pill--pending")
        self.assertNotContains(response, "css/account-status.css")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_registration_confirmation_is_distinct_and_not_cached(self):
        response = self.client.post(reverse("users:register"), {
            "full_name": "New Status Member", "email": "new-status@example.org",
            "cellphone": "+27821234567", "study_path": "DS", "level": "JNR",
            "github_url": "https://github.com/example",
            "password1": self.password, "password2": self.password,
        })
        self.assertContains(response, "Your participant account has been created successfully.", status_code=201)
        self.assertContains(response, "Data Science", status_code=201)
        self.assertContains(response, "Junior", status_code=201)
        self.assertContains(response, "Pending approval", status_code=201)
        self.assertIn("no-store", response.headers["Cache-Control"])
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_unknown_legacy_status_fails_closed_without_raw_profile_codes(self):
        self.profile.active_status = "legacy"
        self.profile.study_path = "UNKNOWN_CODE"
        self.profile.level = None
        self.profile.save()
        response = self.sign_in()
        self.assertContains(response, "Account unavailable", status_code=403)
        self.assertContains(response, "Locked", status_code=403)
        self.assertContains(response, "Not specified", status_code=403)
        self.assertNotContains(response, "UNKNOWN_CODE", status_code=403)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_approved_status_template_does_not_claim_session_access(self):
        from django.contrib.auth.models import AnonymousUser
        from django.test import RequestFactory
        from .views import status_page
        self.profile.active_status = "approved"
        request = RequestFactory().get("/")
        request.user = AnonymousUser()
        response = status_page(request, self.profile)
        self.assertContains(response, "Account approved", status_code=403)
        self.assertContains(response, "Sign-in required", status_code=403)
        self.assertNotContains(response, "While you wait", status_code=403)

    def test_status_styles_are_isolated(self):
        from django.contrib.staticfiles import finders
        self.assertIsNotNone(finders.find("css/account-status.css"))
        for route in ("users:home", "users:login", "users:register"):
            response = self.client.get(reverse(route))
            self.assertNotContains(response, "css/account-status.css")


class UnifiedWebsiteShellTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="website-shell-participant")
        self.profile = User_Registration_Table.objects.create(
            user=self.user, active_status="approved", study_path="FRT_DEV", level="BGR")
        self.client.force_login(self.user)

    def test_all_participant_workspaces_share_side_navigation(self):
        from django.contrib.staticfiles import finders
        for route in ("users:workspace", "dashboard:participant", "learning:content_list",
                      "learning:engineering_studio", "learning:python_studio",
                      "learning:saved_lessons", "learning:my_submissions"):
            with self.subTest(route=route):
                response = self.client.get(reverse(route))
                self.assertContains(response, 'class="site-sidebar"', count=1)
                self.assertContains(response, 'class="site-menu-panel"', count=1)
                self.assertContains(response, 'class="site-mobile-header"', count=1)
                self.assertContains(response, "css/site-shell.css")
                for old in ("journey-mobile-nav", "roadmap-mobile-nav", "cp-mobile-nav",
                            'class="journey-sidebar"', 'class="roadmap-sidebar"', 'class="cp-sidebar"',
                            'class="main-header"'):
                    self.assertNotContains(response, old)
                self.assertNotContains(response, reverse("learning:grading_inbox"))
                self.assertNotContains(response, reverse("dashboard:admin_dashboard"))
                self.assertContains(response, reverse("learning:my_submissions"))
                self.assertContains(response, 'name="csrfmiddlewaretoken"')
        self.assertIsNotNone(finders.find("css/site-shell.css"))

    def test_staff_navigation_respects_role_and_participant_access(self):
        from users.models import RoleGrant
        RoleGrant.objects.create(user=self.user, role="assessor")
        response = self.client.get(reverse("learning:grading_inbox"))
        self.assertContains(response, "No eligible submissions.")
        self.assertContains(response, 'class="site-menu-panel"')
        self.assertNotContains(response, reverse("dashboard:admin_dashboard"))
        self.profile.active_status = "suspended"
        self.profile.save(update_fields=["active_status"])
        response = self.client.get(reverse("users:workspace"))
        self.assertNotContains(response, reverse("learning:grading_inbox"))
        self.assertNotContains(response, reverse("dashboard:participant"))
        self.assertContains(response, reverse("dashboard:assessor"))
        self.assertEqual(self.client.get(reverse("learning:grading_inbox")).status_code, 403)

    def test_admin_without_participant_role_has_only_authorized_links(self):
        admin = User.objects.create_superuser(username="website-shell-admin")
        self.client.force_login(admin)
        for route in ("users:workspace", "dashboard:admin_dashboard", "learning:grading_inbox"):
            response = self.client.get(reverse(route))
            self.assertContains(response, 'class="site-sidebar"')
            self.assertContains(response, reverse("dashboard:accounts"))
            self.assertContains(response, reverse("learning:grading_inbox"))
            self.assertNotContains(response, reverse("dashboard:participant"))
            self.assertNotContains(response, reverse("learning:my_submissions") + '"')
        self.assertEqual(self.client.get(reverse("dashboard:participant")).status_code, 403)

    def test_public_home_is_concise_and_remains_public(self):
        self.client.logout()
        response = self.client.get(reverse("users:home"))
        self.assertContains(response, "Your competence journey")
        self.assertContains(response, "Sign in")
        self.assertContains(response, "Register")
        self.assertNotContains(response, 'class="site-sidebar"')
        self.assertNotContains(response, 'class="bih-section-intro"')
        self.assertNotContains(response, 'class="bih-intro"')


class LearnerFirstNavigationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="ux-learner", password="Strong-local-test!123")
        self.profile = User_Registration_Table.objects.create(user=self.user, active_status="approved", study_path="DS")
        self.client.force_login(self.user)

    def test_single_role_cannot_switch_to_admin(self):
        url = reverse("users:switch_workspace")
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.post(url, {"role":"admin"}).status_code, 403)
        self.assertEqual(self.client.get(reverse("dashboard:admin_dashboard")).status_code, 403)
        self.assertRedirects(self.client.get(reverse("users:login")), reverse("dashboard:participant"), fetch_redirect_response=False)

    def test_role_switch_remembers_preference_and_rechecks_revocation(self):
        RoleGrant.objects.create(user=self.user, role="administrator")
        learner = self.client.get(reverse("dashboard:participant"))
        self.assertContains(learner, "Switch workspace")
        self.assertNotContains(learner, reverse("dashboard:admin_dashboard"))
        response = self.client.post(reverse("users:switch_workspace"), {"role":"admin"})
        self.assertRedirects(response, reverse("dashboard:admin_dashboard"), fetch_redirect_response=False)
        self.assertIn("bih_preferred_workspace", response.cookies)
        self.assertRedirects(self.client.get(reverse("users:login")), reverse("dashboard:admin_dashboard"), fetch_redirect_response=False)
        self.client.post(reverse("users:logout"))
        response = self.client.post(reverse("users:login"), {"email":"ux-learner","password":"Strong-local-test!123"})
        self.assertRedirects(response, reverse("dashboard:admin_dashboard"), fetch_redirect_response=False)
        RoleGrant.objects.filter(user=self.user, role="administrator").delete()
        self.assertRedirects(self.client.get(reverse("users:login")), reverse("dashboard:participant"), fetch_redirect_response=False)
        self.assertEqual(self.client.post(reverse("users:switch_workspace"), {"role":"admin"}).status_code, 403)

    def test_switch_requires_csrf(self):
        from django.test import Client
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post(reverse("users:switch_workspace"), {"role":"learner"}).status_code, 403)
