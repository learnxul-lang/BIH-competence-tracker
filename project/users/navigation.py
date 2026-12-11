"""Navigation permissions mirror the existing request-time access predicates."""
from .access import is_participant, is_administrator, is_assessor


def site_navigation(request):
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {}
    participant = is_participant(user)
    administrator = is_administrator(user)
    assessor = is_assessor(user)
    return {"site_participant": participant, "site_administrator": administrator,
            "site_assessor": assessor, "site_can_grade": administrator or (assessor and participant)}
