from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET, require_POST
from users.access import approved_participant, staff_required
from users.models import User_Registration_Table

@approved_participant
@require_GET
def participant_view(request):
    profile = User_Registration_Table.objects.get(user=request.user)
    return render(request, "participant_dashboard.html", {"profile": profile})

@staff_required
@require_GET
def admin_view(request):
    return redirect("admin:index")

@staff_required
@require_POST
def approve_participant_view(request):
    return HttpResponse("Use Django administration to manage approvals.", status=501)

@staff_required
@require_GET
def admin_participant_detail_view(request):
    return HttpResponse("Participant details are not implemented yet.", status=501)
