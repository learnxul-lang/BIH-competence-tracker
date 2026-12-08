from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase
from project.database_config import postgres_url_config


class HostedDatabaseConfigurationTests(SimpleTestCase):
    def test_pooled_url_preserves_encoded_credentials(self):
        db = postgres_url_config("postgresql://bih:p%40ss@db.example.org:6543/bih?sslmode=require&channel_binding=require",
                                 production=True, serverless=True)
        self.assertEqual(db["PASSWORD"], "p@ss")
        self.assertEqual(db["PORT"], "6543")
        self.assertEqual(db["CONN_MAX_AGE"], 0)
        self.assertTrue(db["DISABLE_SERVER_SIDE_CURSORS"])

    def test_production_rejects_insecure_tls(self):
        with self.assertRaises(ImproperlyConfigured):
            postgres_url_config("postgresql://bih:password@db.example.org/bih?sslmode=disable", production=True)

    def test_malformed_url_does_not_leak_password(self):
        with self.assertRaisesMessage(ImproperlyConfigured, "Invalid PostgreSQL connection URL"):
            postgres_url_config("postgresql://bih:secret@db.example.org:bad/bih", production=True)


from django.contrib.auth import get_user_model
from django.core.management.base import CommandError
from django.test import TestCase
from users.management.commands.bootstrap_founder import bootstrap_founder
from users.models import AuthAuditEvent, User_Registration_Table


class FounderBootstrapTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="founder@example.invalid", email="founder@example.invalid", password="Synthetic!8-Hills-Cloud")
        self.profile = User_Registration_Table.objects.create(user=self.user)

    def test_exact_identity_is_approved_once_without_password_change(self):
        original_hash = self.user.password
        self.assertEqual(bootstrap_founder("FOUNDER@example.invalid"), self.user.pk)
        self.user.refresh_from_db()
        self.profile.refresh_from_db()
        self.assertTrue(self.user.is_superuser and self.user.is_staff)
        self.assertEqual(self.profile.active_status, "approved")
        self.assertEqual(self.user.password, original_hash)
        bootstrap_founder(self.user.email)
        self.assertEqual(AuthAuditEvent.objects.filter(action="founder_bootstrapped").count(), 1)

    def test_another_superuser_blocks_bootstrap(self):
        get_user_model().objects.create_superuser(username="existing", password="Synthetic!9-Other-Cloud")
        with self.assertRaises(CommandError):
            bootstrap_founder(self.user.email)
        self.user.refresh_from_db()
        self.profile.refresh_from_db()
        self.assertFalse(self.user.is_superuser)
        self.assertEqual(self.profile.active_status, "pending")

    def test_unknown_or_ambiguous_identity_blocks_bootstrap(self):
        with self.assertRaises(CommandError):
            bootstrap_founder("absent@example.invalid")
        get_user_model().objects.create_user(username="another", email=self.user.email)
        with self.assertRaises(CommandError):
            bootstrap_founder(self.user.email)
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_superuser)

    def test_suspended_participant_cannot_be_promoted(self):
        self.profile.active_status = "suspended"
        self.profile.save(update_fields=["active_status"])
        with self.assertRaises(CommandError):
            bootstrap_founder(self.user.email)
