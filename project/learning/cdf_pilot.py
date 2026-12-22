"""Fail-closed production pilot cohort; never relax participant prerequisites."""
import os
from django.conf import settings
from users.access import is_participant, learning_study_path
from .public_learning import flag

def cohort_required():
    return settings.ENVIRONMENT == "production" or flag("BIH_CDF_GATEWAY_COHORT_REQUIRED")

def cohort_ids():
    raw = getattr(settings, "BIH_CDF_GATEWAY_COHORT_IDS", os.environ.get("BIH_CDF_GATEWAY_COHORT_IDS", ""))
    if not isinstance(raw, str) or len(raw) > 4000:
        return frozenset()
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    if len(parts) > 50 or any(not p.isascii() or not p.isdecimal() or len(p) > 18 or int(p) <= 0 for p in parts):
        return frozenset()
    return frozenset(int(p) for p in parts)

def pilot_member(user):
    return bool(is_participant(user) and learning_study_path(user) in {"DS","DE"} and
                (not cohort_required() or user.pk in cohort_ids()))

def pilot_available(user):
    return flag("BIH_CDF_GATEWAY_PILOT_ENABLED") and pilot_member(user)
