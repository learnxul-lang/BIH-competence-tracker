"""One-time operator command for a dedicated, empty or existing BIH database."""
import secrets
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.test import Client
from django.urls import reverse
from users.models import User_Registration_Table
from users.services import change_approval

class Command(BaseCommand):
    help = "Apply BIH migrations and verify synthetic registration/login without retaining test records."

    def handle(self, *args, **options):
        if not settings.PRODUCTION or not settings.USE_DIRECT or connection.vendor != "postgresql":
            raise CommandError("Requires production configuration and a direct PostgreSQL connection.")
        tables = set(connection.introspection.table_names())
        allowed_prefixes = ("auth_", "django_", "users_", "learning_")
        if any(not name.startswith(allowed_prefixes) for name in tables):
            raise CommandError("Unexpected tables found; refusing to migrate a non-dedicated database.")
        if tables and "django_migrations" not in tables:
            raise CommandError("Existing schema is not recognized; refusing migration.")
        if tables:
            with connection.cursor() as cursor:
                cursor.execute("SELECT DISTINCT app FROM django_migrations")
                apps = {row[0] for row in cursor.fetchall()}
            if not apps.issubset({"admin", "auth", "contenttypes", "sessions", "users", "learning"}):
                raise CommandError("Unrecognized migration history; refusing migration.")
        call_command("migrate", interactive=False, verbosity=1)
        call_command("migrate", check_unapplied=True, verbosity=0)
        self.stdout.write("Migration check passed.")
        # All synthetic changes, including audit and throttle counters, are rolled back.
        User = get_user_model()
        host = settings.ALLOWED_HOSTS[0]
        if not host or host.startswith("."):
            raise CommandError("An explicit host is required for the smoke test.")
        client = Client(HTTP_HOST=host)
        password = secrets.token_urlsafe(24) + "!9Aa"
        identity = f"smoke-{secrets.token_hex(8)}@example.invalid"
        with transaction.atomic():
            try:
                data = {"full_name": "Synthetic smoke test", "email": identity,
                        "cellphone": "+27821234567", "study_path": "CLOUD", "level": "BGR",
                        "github_url": "https://github.com/example", "password1": password, "password2": password}
                registration = client.post(reverse("users:register"), data, secure=True)
                if registration.status_code != 201:
                    raise CommandError(f"Registration smoke test returned HTTP {registration.status_code}.")
                user = User.objects.get(username=identity)
                profile = user.user_registration_table
                if profile.active_status != "pending" or not user.check_password(password):
                    raise CommandError("Registration state or password verification failed.")
                denied = client.post(reverse("users:login"), {"email": identity, "password": password}, secure=True)
                if denied.status_code != 403:
                    raise CommandError("Pending participant access was not blocked.")
                admin = User.objects.create_superuser(username="smoke-admin-" + secrets.token_hex(8),
                                                      email="", password=secrets.token_urlsafe(32))
                change_approval(admin, profile.pk, "approved")
                login = client.post(reverse("users:login"), {"email": identity, "password": password}, secure=True)
                if login.status_code != 302 or client.get(reverse("dashboard:participant"), secure=True).status_code != 200:
                    raise CommandError("Approved participant login failed.")
                if client.post(reverse("users:logout"), secure=True).status_code != 302:
                    raise CommandError("Logout smoke test failed.")
            finally:
                transaction.set_rollback(True)
        self.stdout.write(self.style.SUCCESS("Registration, pending denial, approval, login and logout verified; test records rolled back."))
