import logging
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST, require_http_methods
from .forms import User_Registration_Form, Login_Form
from .models import User_Registration_Table

logger = logging.getLogger(__name__)

def home(request):
    return render(request, "base.html")

def status_page(request, profile):
    return render(request, "pending_approval.html", {"profile": profile}, status=403)

@require_http_methods(["GET", "POST"])
def register_view(request):
    form = User_Registration_Form(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            with transaction.atomic():
                user = User.objects.create_user(username=data["email"], email=data["email"], password=data["password1"])
                profile = User_Registration_Table.objects.create(
                    user=user, full_name=data["full_name"], cellphone=data["cellphone"],
                    study_path=data["study_path"], level=data["level"], github_url=data["github_url"])
        except IntegrityError:
            form.add_error("email", "Registration could not be completed with these details.")
        else:
            logger.info("Participant registration created (user_id=%s)", user.pk)
            return render(request, "pending_approval.html", {"profile": profile}, status=201)
    return render(request, "register.html", {"form": form})

@require_http_methods(["GET", "POST"])
def login_view(request):
    form = Login_Form(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        user = authenticate(request, username=form.cleaned_data["email"], password=form.cleaned_data["password"])
        if user is not None:
            profile = User_Registration_Table.objects.filter(user=user).first()
            if user.is_staff or (profile and profile.active_status == "approved"):
                login(request, user)
                return redirect("dashboard:participant" if profile and profile.active_status == "approved" else "admin:index")
            if profile:
                return status_page(request, profile)
        messages.error(request, "Invalid credentials or account unavailable.")
    return render(request, "login.html", {"form": form})

@require_POST
def logout_view(request):
    logout(request)
    return redirect("users:home")
