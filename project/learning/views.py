from django.http import HttpResponse
from django.shortcuts import render
from .catalog import resource_catalog
from .centre import decorate_library
from .roadmap import decorate_roadmap
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from users.access import approved_participant, staff_required

def unavailable():
    return HttpResponse("Learning functionality is not implemented yet.", status=501)

@approved_participant
@never_cache
@require_GET
def content_view(request):
    scope = request.GET.get("scope", "department")
    if scope not in {"department", "shared"}:
        scope = "department"
    profile = request.user.user_registration_table
    context = decorate_library(resource_catalog(profile.study_path, request.GET.get("q", ""), scope), request.user)
    # Empty source files are not learning materials. Keep them indexed, but
    # exclude them from the reading interface; withheld items are staff-only.
    groups = []
    for group in context["groups"]:
        items = [item for item in group["items"] if item["available"] and
                 (context["can_review"] or item["review_status"] != "blocked")]
        if items:
            parts = group["name"].split(" / ")
            label = " / ".join(parts[1:]) if len(parts) > 1 and parts[0] in {"DATA SCIENCE", "SOFTWARE DEVELOPMENT", "CYBERSECURITY"} else group["name"]
            groups.append({"name": group["name"], "label": label, "items": items})
    # Keep the required foundation visible above all specialist resources.
    if context.get("foundation_gate") and scope == "department":
        for group in groups:
            group["items"].sort(key=lambda item: item["key"] != context["foundation_gate"]["key"])
        groups.sort(key=lambda group: not any(item["key"] == context["foundation_gate"]["key"] for item in group["items"]))
    context["groups"] = groups
    return render(request, "resource_library.html", decorate_roadmap(context, request.user, profile))

@approved_participant
@require_GET
def task_view(request):
    return unavailable()

@approved_participant
@require_http_methods(["GET", "POST"])
def create_task_view(request):
    return unavailable()

@approved_participant
@require_POST
def update_progress_view(request):
    return unavailable()

@approved_participant
@require_POST
def add_comment_view(request):
    return unavailable()

@staff_required
@require_POST
def set_lab_estimate_view(request):
    return unavailable()
