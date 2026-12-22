"""Private candidate dashboard, independent moderation and locked transcript."""
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods, require_safe
from users.access import is_administrator
from users.learning_library import is_learning_host
from .public_learning import enabled, flag
from .ds101_gateway_project_views import private_render, private_headers
from .ds101_gateway_supervised_views import qualified
from .ds101_gateway_results import (VERSION, source_grades, summary, fingerprint,
    can_moderate, finalise, progression_eligible, A_VERSION, B_VERSION, C_VERSION)
from .models import GatewayFinalResult, GatewayTheoryAttempt, GatewayPracticalAttempt, GatewayProjectAttempt

NS = "public_learning:ds101_gateway_results"


def gate(request):
    if not is_learning_host(request) or not enabled() or not flag("BIH_DS101_GATEWAY_RESULTS_ENABLED"):
        raise Http404


def context(user, moderator=None):
    record = GatewayFinalResult.objects.filter(user=user, version=VERSION).first()
    grades = source_grades(user)
    report = summary(grades)
    # Only safe aggregate rows reach the candidate or moderator template.
    shown = record.snapshot if record else report
    return dict(candidate=user, record=record, rows=shown["rows"], total=shown["total"],
                verified=shown["verified"], complete=shown["complete"],
                competent=shown["competent"], blocked=shown["section_blocked"],
                drift=bool(record and report != record.snapshot),
                moderator_view=moderator is not None,
                can_approve=bool(moderator and not record and report["complete"] and
                                 qualified(user) and can_moderate(moderator,user,grades)),
                revision=fingerprint(report),
                progression=progression_eligible(user))


@never_cache
@require_safe
def candidate(request):
    gate(request)
    if not qualified(request.user):
        raise PermissionDenied
    return private_render(request, "ds101_gateway_results.html", context(request.user))


@never_cache
@require_safe
def queue(request):
    gate(request)
    if not is_administrator(request.user):
        raise PermissionDenied
    # Paginated queue includes candidates who have started any gateway section.
    from django.core.paginator import Paginator
    from django.db.models import Q
    users = get_user_model().objects.filter(
        Q(pk__in=GatewayTheoryAttempt.objects.filter(version=A_VERSION).values("user_id")) |
        Q(pk__in=GatewayPracticalAttempt.objects.filter(version=B_VERSION).values("user_id")) |
        Q(pk__in=GatewayProjectAttempt.objects.filter(version=C_VERSION).values("user_id"))
    ).exclude(pk=request.user.pk).order_by("pk")
    page = Paginator(users, 25).get_page(request.GET.get("page"))
    return private_render(request, "ds101_gateway_results.html", dict(queue=page, queue_view=True))


@never_cache
@csrf_protect
@require_http_methods(["GET", "POST"])
def moderate(request, user_id):
    gate(request)
    if not is_administrator(request.user) or request.user.pk == user_id:
        raise PermissionDenied
    user = get_object_or_404(get_user_model(), pk=user_id)
    if request.method == "POST":
        if request.POST.getlist("revision") != [request.POST.get("revision")] or request.POST.getlist("note") != [request.POST.get("note")]:
            return private_headers(HttpResponseBadRequest("Invalid moderation request."))
        try:
            finalise(user, request.user, request.POST["revision"], request.POST["note"])
        except ValueError as exc:
            return private_headers(HttpResponse(str(exc), status=409))
        return redirect(NS+"_moderate", user_id=user.pk)
    return private_render(request, "ds101_gateway_results.html", context(user, request.user))
