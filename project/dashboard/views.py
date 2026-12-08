from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST
from learning.catalog import dashboard_resources, load_catalog
from learning.models import LessonReview
from users.access import approved_participant, administrator_required, assessor_required, superuser_required
from users.models import AuthAuditEvent, RoleGrant, User_Registration_Table
from users.services import TRANSITIONS, change_approval, change_role, change_account_active

User = get_user_model()


@approved_participant
@require_GET
def participant_view(request):
    profile = User_Registration_Table.objects.get(user=request.user)
    revision, _ = load_catalog()
    blocked = set(LessonReview.objects.filter(revision=revision, status="blocked").values_list("lesson_key", flat=True))
    resources = [item for item in dashboard_resources(profile.study_path) if item["key"] not in blocked]
    return render(request, "participant_dashboard.html", {"profile": profile, "resources": resources})


@administrator_required
@require_GET
def admin_view(request):
    profiles = User_Registration_Table.objects.select_related("user").order_by("pk")
    return render(request, "admin_workspace.html", {
        "profiles": profiles[:100], "pending_count": profiles.filter(active_status="pending").count(),
        "total_count": profiles.count()})


@administrator_required
@require_GET
def admin_participant_detail_view(request, profile_id):
    profile = get_object_or_404(User_Registration_Table.objects.select_related("user"), pk=profile_id)
    return render(request, "participant_detail.html", {
        "profile": profile, "transitions": sorted(TRANSITIONS.get(profile.active_status, set()))})


@administrator_required
@require_POST
def approve_participant_view(request, profile_id):
    get_object_or_404(User_Registration_Table, pk=profile_id)
    try:
        change_approval(request.user, profile_id, request.POST.get("status"))
    except ValidationError as error:
        messages.error(request, error.message)
    except User_Registration_Table.DoesNotExist:
        return HttpResponseBadRequest("Participant no longer exists.")
    else:
        messages.success(request, "Participant status updated.")
    return redirect("dashboard:admin_participant_detail", profile_id=profile_id)


@assessor_required
@require_GET
def assessor_view(request):
    return render(request, "assessor_workspace.html")


@superuser_required
@require_GET
def accounts_view(request):
    return render(request, "accounts_workspace.html", {
        "accounts": User.objects.prefetch_related("bih_roles").order_by("pk")[:100],
        "role_choices": RoleGrant.Role.choices})


@superuser_required
@require_POST
def role_view(request, user_id):
    get_object_or_404(User, pk=user_id)
    action = request.POST.get("action")
    if action not in {"grant", "revoke"}:
        return HttpResponseBadRequest("Invalid action.")
    try:
        change_role(request.user, user_id, request.POST.get("role"), action == "grant")
    except ValidationError:
        return HttpResponseBadRequest("Invalid role.")
    except User.DoesNotExist:
        return HttpResponseBadRequest("Account no longer exists.")
    return redirect("dashboard:accounts")


@superuser_required
@require_POST
def account_active_view(request, user_id):
    get_object_or_404(User, pk=user_id)
    action = request.POST.get("action")
    if action not in {"enable", "disable"}:
        return HttpResponseBadRequest("Invalid action.")
    try:
        change_account_active(request.user, user_id, action == "enable")
    except User.DoesNotExist:
        return HttpResponseBadRequest("Account no longer exists.")
    return redirect("dashboard:accounts")


@administrator_required
@require_GET
def audit_view(request):
    return render(request, "audit_workspace.html", {
        "events": AuthAuditEvent.objects.select_related("actor", "subject")[:100]})
