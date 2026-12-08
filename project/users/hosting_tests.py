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
