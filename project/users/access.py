from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from .models import User_Registration_Table

def approved_participant(view):
    @login_required
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not User_Registration_Table.objects.filter(user=request.user, active_status="approved").exists():
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapped

def staff_required(view):
    @login_required
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapped
