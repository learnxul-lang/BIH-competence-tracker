"""Optional, first-party, consented attribution. Never grants privileges."""
import logging
import os
import secrets
from datetime import timedelta
from urllib.parse import urlsplit

from django.conf import settings
from django.core import signing
from django.core.cache import cache
from django.db import DatabaseError
from django.db.models import Count, Q
from django.http import Http404, HttpResponse, HttpResponseBadRequest
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_GET
from users.access import administrator_required
from users.services import throttle
from .models import AcquisitionFlow, AcquisitionEvent

logger=logging.getLogger(__name__)
SOURCES={"google","bing","duckduckgo","unknown"}
EVENTS={"public_lesson_view","simulation_interaction","practice_cta_click","registration_started","registration_submitted","membership_approved","first_practice_completed"}


def enabled():
    return getattr(settings,"BIH_V4_ANALYTICS_ENABLED",os.environ.get("BIH_V4_ANALYTICS_ENABLED")=="true") is True


def source_for(request):
    try:
        host=urlsplit(request.META.get("HTTP_REFERER","")).hostname or ""
    except ValueError:
        host=""
    if host in {"google.com","www.google.com","google.co.za","www.google.co.za"}:
        return "google"
    if host in {"bing.com","www.bing.com"}:
        return "bing"
    if host in {"duckduckgo.com","www.duckduckgo.com"}:
        return "duckduckgo"
    return "unknown"


def flow_for(request):
    if not enabled():
        return None
    token=request.session.get("v4_consent")
    if token:
        flow=AcquisitionFlow.objects.filter(token=token,expires_at__gt=timezone.now()).first()
        if flow and (flow.user_id is None or (request.user.is_authenticated and flow.user_id==request.user.pk)):
            return flow
    if request.user.is_authenticated:
        return AcquisitionFlow.objects.filter(user=request.user,expires_at__gt=timezone.now()).first()
    return None


def event(flow,name,lesson=""):
    if flow and name in EVENTS and flow.expires_at>timezone.now():
        AcquisitionEvent.objects.get_or_create(flow=flow,event=name,lesson=lesson)


def tracking_context(request):
    if not enabled():
        return {"enabled":False}
    try:
        # Clean up expired analytics on the first classroom visit each day.
        # Never touch accounts, submissions or grades.
        if cache.add("v4-expiry-sweep", True, timeout=86400):
            AcquisitionFlow.objects.filter(expires_at__lte=timezone.now()).delete()
        flow=flow_for(request)
        return {"enabled":True,"consented":bool(flow),
                "source":signing.dumps(source_for(request),salt="bih-v4-source")}
    except DatabaseError:
        logger.warning("V4 analytics unavailable")
        return {"enabled":False}


def track_view(request,lesson):
    if enabled() and request.method=="GET":
        try:
            event(flow_for(request),"public_lesson_view",lesson)
        except DatabaseError:
            logger.warning("V4 analytics unavailable")


@require_POST
@never_cache
def consent(request):
    if not enabled():
        raise Http404
    from learning.public_learning import enabled as public_enabled, published_lessons
    if not public_enabled():
        raise Http404
    rows=published_lessons()
    from learning.public_learning import lesson_url
    from learning.route_consolidation import canonical_paths
    from learning.df_professional import KEYS
    from learning.sql_mastery import lessons
    paths=canonical_paths(rows) | {reverse("public_learning:course"),*(lesson_url(row) for row in rows),
           *(reverse("public_learning:module",args=[row["module"]]) for row in rows),
           *(reverse("public_learning:guest_professional", args=[key]) for key in KEYS),
           *(reverse("public_learning:guest_sql", args=[row["id"]]) for row in lessons())}
    from users.learning_library import is_learning_host
    ds_paths = {}
    if is_learning_host(request):
        from learning.ds101 import public_rows
        ds_paths = {reverse("public_learning:ds101_lesson", args=[r["key"]]): "ds101:" + r["key"]
                    for r in public_rows()}
        ds_paths[reverse("public_learning:ds101_home")] = "ds101:overview"
        paths.update(ds_paths)
    path=request.POST.get("return_to","")
    if path not in paths:
        path=reverse("public_learning:guest_home")
    action=request.POST.get("action")
    lesson=request.POST.get("lesson","course")
    if path in ds_paths:
        lesson = ds_paths[path]
    elif lesson not in {"course",*(row["id"] for row in rows)}:
        return HttpResponseBadRequest("Unknown public lesson.")
    try:
        flow=flow_for(request)
        if action=="withdraw":
            if flow:
                flow.delete()
            request.session.pop("v4_consent",None)
        elif action=="accept":
            if flow is None:
                if not throttle("v4_consent", request.META.get("REMOTE_ADDR") or "anonymous-consent"):
                    return HttpResponse("Too many requests.",status=429)
                try:
                    source=signing.loads(request.POST.get("source",""),salt="bih-v4-source",max_age=3600)
                except signing.BadSignature:
                    source="unknown"
                if source not in SOURCES:
                    source="unknown"
                # An expired account-linked flow may be removed before a new consent.
                if request.user.is_authenticated:
                    AcquisitionFlow.objects.filter(user=request.user,expires_at__lte=timezone.now()).delete()
                flow=AcquisitionFlow.objects.create(token=secrets.token_hex(32),source=source,
                    user=request.user if request.user.is_authenticated else None,expires_at=timezone.now()+timedelta(days=30))
            request.session["v4_consent"]=flow.token
            event(flow,"public_lesson_view",lesson)
        elif action in {"register","practice","simulation"}:
            if not flow:
                return HttpResponseBadRequest("Analytics consent required.")
            if action=="simulation":
                event(flow,"simulation_interaction",lesson)
                return HttpResponse(status=204)
            if action=="practice":
                event(flow,"practice_cta_click",lesson)
            if action=="register":
                event(flow,"registration_started")
                return redirect("users:register")
            return redirect("v4learning:practice")
        else:
            return HttpResponseBadRequest("Unknown action.")
    except DatabaseError:
        logger.warning("V4 analytics unavailable")
        return HttpResponse("Analytics temporarily unavailable.",status=503)
    return redirect(path)


def registration_started(request):
    if not enabled():
        return
    try:
        event(flow_for(request),"registration_started")
    except DatabaseError:
        logger.warning("V4 analytics unavailable")


def registration_submitted(request,user):
    if not enabled():
        return
    try:
        flow=flow_for(request)
        if flow and flow.user_id is None and not AcquisitionFlow.objects.filter(user=user).exists():
            flow.user=user
            flow.save(update_fields=["user"])
            event(flow,"registration_submitted")
            request.session.pop("v4_consent",None)
    except DatabaseError:
        logger.warning("V4 analytics unavailable")


def member_event(user,name):
    if not enabled():
        return
    try:
        event(AcquisitionFlow.objects.filter(user=user,expires_at__gt=timezone.now()).first(),name)
    except DatabaseError:
        logger.warning("V4 analytics unavailable")


def practice_completed(user):
    member_event(user,"first_practice_completed")


@administrator_required
@require_GET
@never_cache
def report(request):
    if not enabled():
        raise Http404
    active = AcquisitionEvent.objects.filter(flow__expires_at__gt=timezone.now())
    rows = active.values("flow__source", "event").annotate(
        flows=Count("flow_id", distinct=True)).order_by("flow__source", "event")
    daily = active.filter(event="registration_submitted").values(
        "created_at__date", "flow__source").annotate(
        submissions=Count("flow_id", distinct=True)).order_by("-created_at__date", "flow__source")
    totals = active.filter(flow__source="google").aggregate(**{
        name: Count("flow_id", filter=Q(event=name), distinct=True)
        for name in ("public_lesson_view", "registration_started", "registration_submitted")
    })
    return render(request, "v4learning/analytics.html", {"rows": rows, "daily": daily, "totals": totals})
