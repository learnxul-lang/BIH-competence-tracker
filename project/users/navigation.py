"""Role-aware navigation preferences; authorization remains in access.py."""
from .access import is_participant, is_administrator, is_assessor

ROLE_ROUTES = {"learner": "dashboard:participant", "admin": "dashboard:admin_dashboard",
               "assessor": "dashboard:assessor"}

def available_roles(user):
    return [role for role, allowed in (("learner", is_participant(user)),
            ("admin", is_administrator(user)), ("assessor", is_assessor(user))) if allowed]

def preferred_route(request):
    roles = available_roles(request.user)
    preferred = request.session.get("bih_workspace")
    if preferred not in roles:
        saved = request.get_signed_cookie("bih_preferred_workspace", default="", max_age=60*60*24*90)
        owner, _, role = saved.partition(":")
        if owner == str(request.user.pk) and role in roles:
            preferred = role
    return ROLE_ROUTES[preferred if preferred in roles else roles[0]] if roles else "users:workspace"

def site_navigation(request):
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {}
    roles = available_roles(user)
    participant, administrator, assessor = (role in roles for role in ("learner", "admin", "assessor"))
    match = request.resolver_match
    route = match.url_name if match else ""
    namespace = match.namespace if match else ""
    staff_route = route in {"admin_dashboard","admin_participant_detail","accounts","audit","assessor",
                            "grading_inbox","grade_submission","submission_inbox","reviews","review_lesson",
                            "foundation_v3_bank","python_configure"}
    mode = "staff" if staff_route or not participant else "learner"
    return {"site_participant": participant, "site_administrator": administrator,
            "site_assessor": assessor, "site_can_grade": administrator or (assessor and participant),
            "site_mode": mode, "site_roles": roles, "site_multi_role": len(roles)>1}
