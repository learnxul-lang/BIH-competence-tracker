from django.http import HttpResponse
from django.shortcuts import render
from .catalog import resource_catalog
from .centre import decorate_library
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
    return render(request, "resource_library.html", decorate_library(resource_catalog(profile.study_path, request.GET.get("q", ""), scope), request.user))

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
