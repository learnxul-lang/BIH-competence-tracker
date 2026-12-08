"""Explicit, operator-only first superuser bootstrap. Never exposed over HTTP."""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.db import connection, transaction
from users.access import is_administrator, is_participant
from users.models import User_Registration_Table
from users.services import audit

User = get_user_model()


@transaction.atomic
def bootstrap_founder(email):
    email = email.strip().lower()
    try:
        validate_email(email)
    except ValidationError:
        raise CommandError("A valid exact account email is required.") from None
    if connection.vendor == "postgresql":
        # Serialize bootstrap and concurrent writes to the auth user table.
        with connection.cursor() as cursor:
            cursor.execute("LOCK TABLE " + connection.ops.quote_name(User._meta.db_table) + " IN SHARE ROW EXCLUSIVE MODE")
    matches = list(User.objects.select_for_update().filter(email__iexact=email)[:2])
    if len(matches) != 1 or matches[0].username.lower() != email:
        raise CommandError("No unique matching registered account; nothing changed.")
    user = matches[0]
    if User.objects.filter(is_superuser=True).exclude(pk=user.pk).exists():
        raise CommandError("Another superuser already exists; nothing changed.")
    if not user.is_active or not user.has_usable_password():
        raise CommandError("Account is inactive or lacks a usable password; nothing changed.")
    try:
        profile = User_Registration_Table.objects.select_for_update().get(user=user)
    except User_Registration_Table.DoesNotExist:
        raise CommandError("Participant profile missing; nothing changed.") from None
    if profile.active_status not in {"pending", "approved"}:
        raise CommandError("Account is not eligible for founding approval; nothing changed.")
    if profile.active_status == "pending":
        profile.active_status = "approved"
        profile.save(update_fields=["active_status"])
        audit("approval_changed", subject=user, detail="pending->approved")
    if not (user.is_superuser and user.is_staff):
        user.is_superuser = True
        user.is_staff = True
        user.save(update_fields=["is_superuser", "is_staff"])
        audit("founder_bootstrapped", subject=user, detail="authorized infrastructure operator")
    user.refresh_from_db()
    profile.refresh_from_db()
    if not (user.is_staff and user.is_superuser and is_administrator(user) and is_participant(user)):
        raise CommandError("Verification failed; changes rolled back.")
    return user.pk


class Command(BaseCommand):
    help = "Approve and grant the first superuser role to one explicitly identified registered participant."

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True)
        parser.add_argument("--confirm-first-superuser", action="store_true")

    def handle(self, *args, **options):
        if not options["confirm_first_superuser"]:
            raise CommandError("Explicit first-superuser confirmation is required.")
        if not settings.PRODUCTION or not settings.USE_DIRECT or connection.vendor != "postgresql":
            raise CommandError("Requires the dedicated production PostgreSQL direct connection.")
        pk = bootstrap_founder(options["email"])
        self.stdout.write(self.style.SUCCESS(f"Founder approval verified: user_id={pk}; participant approved; staff and superuser enabled; password unchanged."))
