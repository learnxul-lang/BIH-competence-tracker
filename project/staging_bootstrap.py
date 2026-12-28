"""Initialize only the isolated DS201 database; synthetic identities, no data imports."""
import hashlib
import hmac
import os
import sys

if os.environ.get("DJANGO_SETTINGS_MODULE") != "project.staging_settings":
    raise RuntimeError("Staging settings required")
import django
django.setup()
from django.contrib.auth import get_user_model
from django.db import connection, transaction
from learning.test_ds201_lab_pilot import user_with_profile
from learning.test_ds201_staging_acceptance import seed_qualified
from learning.ds201_lab_access import gateway_passed
from learning.prerequisites import participant_foundation
from learning.ds101_competency import module_verified

NAMES = ("ds201-render-qualified", "ds201-render-second", "ds201-render-outsider", "ds201-render-ineligible")
REVIEWER = "ds201-render-reviewer"

def password_for(name):
    return hmac.new(os.environ["BIH_STAGING_QA_SECRET"].encode(), name.encode(), hashlib.sha256).hexdigest()

def qualified(user):
    return (participant_foundation(user)["passed"]
            and all(module_verified(user, n) for n in range(1, 7)) and gateway_passed(user))

def main():
    with connection.cursor() as c:
        c.execute("select current_database(), current_user")
        if c.fetchone() != ("bih_ds201_staging", "bih_ds201_staging_owner"):
            raise RuntimeError("Wrong database identity")
    User = get_user_model()
    with transaction.atomic():
        existing = set(User.objects.values_list("username", flat=True))
        expected = set(NAMES) | {REVIEWER}
        if existing and existing != expected:
            raise RuntimeError("Unexpected user records; refusing to seed")
        if not existing:
            reviewer = User.objects.create_user(username=REVIEWER)
            for name in NAMES:
                user = user_with_profile(name)
                user.set_password(password_for(name))
                user.save(update_fields=["password"])
                if name != NAMES[-1]:
                    seed_qualified(user, reviewer)
        users = [User.objects.get(username=name) for name in NAMES]
        if any(not qualified(u) for u in users[:3]) or qualified(users[3]):
            raise RuntimeError("Synthetic qualification mismatch")
        if not all(u.check_password(password_for(u.username)) for u in users):
            raise RuntimeError("Synthetic credentials mismatch")
        print(",".join(str(users[i].pk) for i in (0, 1, 3)))

if __name__ == "__main__":
    main()
