"""Visual previews only; no database or account authentication."""
from django.http import HttpResponseNotAllowed
from django.shortcuts import render
from users.forms import Login_Form, User_Registration_Form

class ReadOnlyPreviewMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method not in {"GET", "HEAD"}:
            return HttpResponseNotAllowed(["GET", "HEAD"])
        # Ignore all incoming cookies so authentication cannot look up a user.
        request.COOKIES.clear()
        response = self.get_response(request)
        response["X-Robots-Tag"] = "noindex, nofollow"
        return response

def home(request):
    return render(request, "preview_home.html", {"preview": True})

def login_preview(request):
    return render(request, "login.html", {"preview": True, "form": Login_Form()})

def register_preview(request):
    return render(request, "register.html", {"preview": True, "form": User_Registration_Form()})

def dashboard(request):
    return render(request, "participant_dashboard.html", {"preview": True, "profile": {
        "full_name": "Demo Participant", "study_path": "Cloud & DevOps", "level": "Beginner"}})

def approval(request):
    return render(request, "pending_approval.html", {"preview": True, "profile": {
        "full_name": "Demo Participant", "user": {"email": "demo@example.invalid", "username": "demo@example.invalid"},
        "get_active_status_display": "Pending Approval"}})
