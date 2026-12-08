from datetime import datetime, timezone
from django.http import HttpResponseNotAllowed
from django.shortcuts import render
from django.contrib.auth.forms import PasswordResetForm
from users.forms import Login_Form, User_Registration_Form


class ReadOnlyPreviewMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method not in {"GET", "HEAD"}:
            return HttpResponseNotAllowed(["GET", "HEAD"])
        request.COOKIES.clear()
        response = self.get_response(request)
        response["X-Robots-Tag"] = "noindex, nofollow"
        return response


def page(request, template, **context):
    return render(request, template, {"preview": True, **context})


def sample_profile(pk=1, status="Pending Approval"):
    return {"pk": pk, "user_id": pk, "full_name": "Demo Participant",
            "study_path": "Cloud & DevOps", "level": "Beginner",
            "get_active_status_display": status,
            "user": {"email": "demo@example.invalid", "username": "demo@example.invalid"}}


def home(request):
    return page(request, "home.html")


def login(request):
    return page(request, "login.html", form=Login_Form())


def register(request):
    return page(request, "register.html", form=User_Registration_Form())


def recovery(request):
    return page(request, "recovery_request.html", form=PasswordResetForm())


def workspace(request):
    return page(request, "workspace.html", participant=True, administrator=True, assessor=True)


def participant(request):
    return page(request, "participant_dashboard.html", profile=sample_profile(status="Approved"))


def approval(request):
    return page(request, "pending_approval.html", profile=sample_profile())


def administrator(request):
    return page(request, "admin_workspace.html", profiles=[sample_profile(), sample_profile(2, "Approved")], pending_count=1, total_count=2)


def detail(request, profile_id):
    return page(request, "participant_detail.html", profile=sample_profile(profile_id), transitions=["approved", "rejected"])


def assessor(request):
    return page(request, "assessor_workspace.html")


def accounts(request):
    demo = {"pk": 1, "username": "demo@example.invalid", "is_active": True, "is_superuser": False,
            "bih_roles": {"all": [{"get_role_display": "Administrator"}, {"get_role_display": "Assessor"}]}}
    return page(request, "accounts_workspace.html", accounts=[demo],
                role_choices=[("administrator", "Administrator"), ("assessor", "Assessor")])


def audit(request):
    return page(request, "audit_workspace.html", events=[
        {"created_at": datetime(2026, 12, 8, 12, tzinfo=timezone.utc), "action": "registered", "actor_id": None, "subject_id": 1, "detail": ""},
        {"created_at": datetime(2026, 12, 8, 13, tzinfo=timezone.utc), "action": "role_granted", "actor_id": 2, "subject_id": 1, "detail": "assessor"},
        {"created_at": datetime(2026, 12, 8, 14, tzinfo=timezone.utc), "action": "approval_changed", "actor_id": 2, "subject_id": 1, "detail": "pending->approved"}])


def unavailable(request, **kwargs):
    return page(request, "preview_unavailable.html")
