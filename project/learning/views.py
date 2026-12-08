from django.http import HttpResponse
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from users.access import approved_participant, staff_required

def unavailable():
    return HttpResponse("Learning functionality is not implemented yet.", status=501)

@approved_participant
@require_GET
def content_view(request):
    return unavailable()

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
