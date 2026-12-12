from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from .models import RoleGrant, User_Registration_Table


def is_participant(user):
    return bool(user.is_authenticated and user.is_active and
                User_Registration_Table.objects.filter(user=user, active_status="approved").exists())


def has_role(user, role):
    if not user.is_authenticated or not user.is_active:
        return False
    return (user.is_superuser and role == RoleGrant.Role.ADMINISTRATOR) or RoleGrant.objects.filter(user=user, role=role).exists()


def is_administrator(user):
    return has_role(user, RoleGrant.Role.ADMINISTRATOR)


def is_assessor(user):
    return has_role(user, RoleGrant.Role.ASSESSOR)


def guarded(predicate):
    def decorate(view):
        @login_required
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if not predicate(request.user):
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return wrapped
    return decorate


approved_participant = guarded(is_participant)
administrator_required = guarded(is_administrator)
assessor_required = guarded(is_assessor)
superuser_required = guarded(lambda user: user.is_active and user.is_superuser)
# Legacy endpoint name; a Django staff flag alone is not a BIH role.
staff_required = administrator_required


def unrestricted_learning(user):
    """Only active Django superusers bypass learning prerequisites."""
    return bool(user.is_authenticated and user.is_active and user.is_superuser)

def learning_profile(user):
    return getattr(user, "user_registration_table", None)

def learning_study_path(user):
    return getattr(learning_profile(user), "study_path", None)

learning_access = guarded(lambda user: unrestricted_learning(user) or is_participant(user))
