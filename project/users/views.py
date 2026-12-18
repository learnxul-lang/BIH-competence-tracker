import logging
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.decorators.debug import sensitive_post_parameters
from django.utils.cache import add_never_cache_headers
from django.views.decorators.http import require_GET, require_POST, require_http_methods
from .access import is_administrator, is_assessor, is_participant
from .forms import User_Registration_Form, Login_Form, RecoveryForm
from .models import User_Registration_Table
from .services import audit, throttle
from .navigation import available_roles, preferred_route, ROLE_ROUTES

logger = logging.getLogger(__name__)
User = get_user_model()


@require_GET
def home(request):
    from learning.public_learning import enabled
    from .learning_library import field_cards, is_learning_host
    context = {"public_learning_available": enabled()}
    # Public learning identity belongs to the learning subdomain only.
    # Authenticated members and the existing tracker hostname retain their home.
    if is_learning_host(request) and not request.user.is_authenticated:
        return render(request, "learning_home.html", {**context, "learning_fields": field_cards()})
    return render(request, "home.html", context)


def status_page(request, profile, *, registration_created=False):
    """Render only the profile already established by registration or authentication."""
    states = {
        "pending": ("Pending approval", "Administrator approval is required before you can access learning content, weekly tasks and participant progress.",
                    "Awaiting approval", "Locked", "Return to sign in"),
        "approved": ("Account approved", "Your participant profile is approved. Sign in again to check your workspace access.",
                     "Approved", "Sign-in required", "Return to sign in"),
        "rejected": ("Application not approved", "Your application was not approved. Contact a BIH administrator for further guidance.",
                     "Not approved", "Locked", "Return home"),
        "suspended": ("Account suspended", "Your participant access is currently suspended. Contact a BIH administrator for assistance.",
                      "Suspended", "Locked", "Return home"),
    }
    state = profile.active_status if profile.active_status in states else "unknown"
    title, description, review, access, action = states.get(state, (
        "Account unavailable", "Contact a BIH administrator for assistance.",
        "Unavailable", "Locked", "Return home"))
    response = render(request, "pending_approval.html", {
        "status_key": state, "status_title": title, "status_description": description,
        "review_label": review, "access_label": access, "action_label": action,
        "primary_signin": state in ("pending", "approved"),
        "participant_name": profile.full_name or "Participant",
        "study_path_label": dict(User_Registration_Form.STUDY_CHOICES).get(profile.study_path, "Not specified"),
        "level_label": dict(User_Registration_Form.LEVELS).get(profile.level, "Not specified"),
        "registration_created": registration_created,
    }, status=201 if registration_created else 403)
    # Personal details must not be retained in intermediary or browser HTTP caches.
    add_never_cache_headers(response)
    return response


@sensitive_post_parameters("password1", "password2")
@require_http_methods(["GET", "POST"])
def register_view(request):
    if request.user.is_authenticated:
        return redirect("users:workspace")
    from v4learning.analytics import registration_started, registration_submitted
    if request.method == "GET":
        registration_started(request)
    form = User_Registration_Form(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        if not throttle("registration", data["email"]):
            return render(request, "register.html", {"form": form}, status=429)
        try:
            with transaction.atomic():
                if User.objects.filter(username__iexact=data["email"]).exists() or User.objects.filter(email__iexact=data["email"]).exists():
                    raise IntegrityError("Existing identity")
                user = User.objects.create_user(username=data["email"], email=data["email"], password=data["password1"])
                profile = User_Registration_Table.objects.create(
                    user=user, full_name=data["full_name"], cellphone=data["cellphone"],
                    study_path=data["study_path"], level=data["level"], github_url=data["github_url"])
                audit("registered", subject=user)
        except IntegrityError:
            form.add_error("email", "Registration could not be completed with these details.")
        else:
            registration_submitted(request, user)
            logger.info("Participant registration created (user_id=%s)", user.pk)
            return status_page(request, profile, registration_created=True)
    return render(request, "register.html", {"form": form})


@sensitive_post_parameters("password")
@require_http_methods(["GET", "POST"])
def login_view(request):
    if request.user.is_authenticated:
        return redirect(preferred_route(request))
    form = Login_Form(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        identifier = form.cleaned_data["email"]
        if not throttle("login", identifier):
            messages.error(request, "Too many attempts. Try again later.")
            return render(request, "login.html", {"form": form}, status=429)
        # Resolve legacy mixed-case usernames; ambiguous identities fail closed.
        candidates = list(User.objects.filter(username__iexact=identifier).values_list("username", flat=True)[:2])
        user = authenticate(request, username=candidates[0] if len(candidates) == 1 else identifier,
                            password=form.cleaned_data["password"])
        if len(candidates) > 1:
            user = None
        if user is not None:
            if is_administrator(user) or is_assessor(user) or is_participant(user):
                login(request, user)
                audit("login_success", actor=user, subject=user)
                return redirect(preferred_route(request))
            profile = User_Registration_Table.objects.filter(user=user).first()
            if profile:
                audit("login_denied", subject=user, detail="participant_not_approved")
                return status_page(request, profile)
        audit("login_failed")
        messages.error(request, "Invalid credentials or account unavailable.")
    return render(request, "login.html", {"form": form})


@login_required
@require_GET
def workspace(request):
    return render(request, "workspace.html", {
        "participant": is_participant(request.user), "administrator": is_administrator(request.user),
        "assessor": is_assessor(request.user)})


@login_required
@require_POST
def switch_workspace(request):
    role = request.POST.get("role")
    if role not in available_roles(request.user):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied
    request.session["bih_workspace"] = role
    response = redirect(ROLE_ROUTES[role])
    response.set_signed_cookie("bih_preferred_workspace", f"{request.user.pk}:{role}", max_age=60*60*24*90, httponly=True, samesite="Lax", secure=not settings.DEBUG)
    return response


@require_POST
def logout_view(request):
    if request.user.is_authenticated:
        audit("logout", actor=request.user, subject=request.user)
    logout(request)
    return redirect("users:home")


class RecoveryRequestView(auth_views.PasswordResetView):
    form_class = RecoveryForm
    template_name = "recovery_request.html"
    email_template_name = "recovery_email.txt"
    subject_template_name = "recovery_subject.txt"
    success_url = reverse_lazy("users:password_reset_done")

    def form_valid(self, form):
        # No account existence disclosure, even for throttled or unconfigured delivery.
        if throttle("password_reset", form.cleaned_data["email"]) and settings.BIH_RESET_EMAIL_ENABLED:
            audit("password_reset_requested")
            try:
                return super().form_valid(form)
            except Exception:
                # Never log the token, email address or transport exception payload.
                logger.warning("Password reset email delivery failed")
        return redirect(self.success_url)


class RecoveryConfirmView(auth_views.PasswordResetConfirmView):
    template_name = "recovery_confirm.html"
    success_url = reverse_lazy("users:password_reset_complete")

    def form_valid(self, form):
        with transaction.atomic():
            response = super().form_valid(form)
            audit("password_reset_completed", subject=self.user)
        return response
