from datetime import datetime, timezone as utc
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from django.utils.crypto import salted_hmac
from .access import is_administrator
from .models import AuthAuditEvent, AuthThrottle, RoleGrant, User_Registration_Table

User = get_user_model()
TRANSITIONS = {
    "pending": {"approved", "rejected"},
    "approved": {"suspended"},
    "rejected": {"pending"},
    "suspended": {"approved", "rejected"},
}


def audit(action, actor=None, subject=None, detail=""):
    return AuthAuditEvent.objects.create(action=action, actor=actor, subject=subject, detail=detail)


def throttle(action, identifier):
    """Fixed-window database counter; global ceiling bounds arbitrary identifier storage."""
    now = timezone.now()
    period = 900
    bucket = int(now.timestamp()) // period
    expires = datetime.fromtimestamp((bucket + 1) * period, tz=utc.utc)

    def increment(label, limit):
        key = salted_hmac("bih.auth.throttle", f"{action}:{bucket}:{label}", algorithm="sha256").hexdigest()
        obj, _ = AuthThrottle.objects.get_or_create(key=key, defaults={"expires_at": expires})
        AuthThrottle.objects.filter(pk=obj.pk).update(count=F("count") + 1)
        obj.refresh_from_db(fields=["count"])
        return obj.count <= limit

    if not increment("global", settings.BIH_AUTH_GLOBAL_LIMIT):
        return False
    return increment("id:" + identifier.strip().casefold(), settings.BIH_AUTH_ACCOUNT_LIMIT)


@transaction.atomic
def change_approval(actor, profile_id, target):
    if not is_administrator(actor):
        raise PermissionDenied
    profile = User_Registration_Table.objects.select_for_update().get(pk=profile_id)
    if profile.user_id == actor.pk:
        raise PermissionDenied("Administrators cannot approve or suspend themselves.")
    old = profile.active_status
    if target not in TRANSITIONS.get(old, set()):
        raise ValidationError("Invalid approval status transition.")
    profile.active_status = target
    profile.save(update_fields=["active_status"])
    audit("approval_changed", actor, profile.user, f"{old}->{target}")
    if target == "approved":
        from v4learning.analytics import member_event
        transaction.on_commit(lambda: member_event(profile.user, "membership_approved"), robust=True)
    return profile


@transaction.atomic
def change_role(actor, user_id, role, grant):
    if not (actor.is_active and actor.is_superuser):
        raise PermissionDenied
    subject = User.objects.select_for_update().get(pk=user_id)
    if subject.pk == actor.pk or subject.is_superuser:
        raise PermissionDenied("Superuser privileges are managed outside the role interface.")
    if role not in RoleGrant.Role.values:
        raise ValidationError("Unknown role.")
    if grant:
        _, changed = RoleGrant.objects.get_or_create(user=subject, role=role)
    else:
        changed = bool(RoleGrant.objects.filter(user=subject, role=role).delete()[0])
    if changed:
        audit("role_granted" if grant else "role_revoked", actor, subject, role)


@transaction.atomic
def change_account_active(actor, user_id, active):
    if not (actor.is_active and actor.is_superuser):
        raise PermissionDenied
    subject = User.objects.select_for_update().get(pk=user_id)
    if subject.pk == actor.pk or subject.is_superuser:
        raise PermissionDenied
    if subject.is_active != active:
        subject.is_active = active
        subject.save(update_fields=["is_active"])
        audit("account_enabled" if active else "account_disabled", actor, subject)
