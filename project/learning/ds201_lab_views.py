"""Protected Module 00 pilot: browser-only execution, server-owned evidence."""
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from .ds201_lab_access import require_learner
from .ds201_lab_pilot import VERSION, LAB_IDS, fixture_source, lab_snapshots
from .models import DS201LabAttempt
from .python_views import studio_response

LIMITS = {"code": 12000, "explanation": 8000, "evidence": 8000}
NS = "public_learning:"


def private_render(request, template, context, status=200):
    response = studio_response(request, template, context, status=status)
    response["Content-Security-Policy"] = response["Content-Security-Policy"].replace(
        "img-src 'self'", "img-src 'self' blob:")
    response["X-Robots-Tag"] = "noindex, nofollow, noarchive"
    response["Referrer-Policy"] = "same-origin"
    return response


def strict_fields(post, allowed):
    return set(post) <= (set(allowed) | {"csrfmiddlewaretoken"}) and all(
        len(post.getlist(key)) == 1 for key in post)


@never_cache
@require_GET
def index(request):
    require_learner(request)
    records = {row.lab_id: row for row in DS201LabAttempt.objects.filter(
        user=request.user, version=VERSION, lab_id__in=LAB_IDS)}
    labs = [{"spec": spec, "attempt": records.get(key)}
            for key, spec in lab_snapshots().items()]
    return private_render(request, "ds201_lab_index.html", {"labs": labs, "version": VERSION})


@never_cache
@csrf_protect
@require_POST
def start(request, lab_id):
    require_learner(request)
    if lab_id not in LAB_IDS:
        raise Http404
    if not strict_fields(request.POST, {"action"}) or request.POST.get("action") != "start":
        return private_render(request, "ds201_lab_error.html",
                              {"message": "Invalid start request."}, 400)
    spec = lab_snapshots()[lab_id]
    # Database uniqueness and get_or_create prevent duplicate attempts on replay.
    row, _ = DS201LabAttempt.objects.get_or_create(
        user=request.user, lab_id=lab_id, version=VERSION,
        defaults={"snapshot": spec, "code": spec["starter"]})
    return redirect(NS + "ds201_lab_attempt", attempt_id=row.pk)


def render_attempt(request, row, status=200, error="", values=None):
    # Never expose any other learner's evidence or non-Module-00 snapshots.
    spec = row.snapshot
    return private_render(request, "ds201_lab_attempt.html", {
        "attempt": row, "lab": spec, "version": VERSION,
        "fixture": fixture_source(spec), "cases": spec["cases"],
        "values": values if values is not None else {
            key: getattr(row, key) for key in LIMITS},
        "error": error,
    }, status)


@never_cache
@csrf_protect
@require_http_methods(["GET", "POST"])
def attempt(request, attempt_id):
    require_learner(request)
    scoped = DS201LabAttempt.objects.filter(
        user=request.user, version=VERSION, lab_id__in=LAB_IDS)
    row = get_object_or_404(scoped, pk=attempt_id)
    if request.method == "GET":
        return render_attempt(request, row)

    if row.status != "draft":
        return render_attempt(request, row, 409, "Already submitted. Evidence is locked.")
    post = request.POST
    if not strict_fields(post, {*LIMITS, "action", "revision"}):
        return render_attempt(request, row, 400, "Unexpected or repeated form fields.")
    action = post.get("action")
    if action not in ("save", "submit"):
        return render_attempt(request, row, 400, "Invalid action.")
    if post.get("revision") != str(row.revision):
        return render_attempt(request, row, 409, "This draft has changed. Your request was not saved.")
    if any(key not in post or len(post[key]) > limit or "\x00" in post[key]
           for key, limit in LIMITS.items()):
        return render_attempt(request, row, 400, "Evidence exceeds a field limit or is incomplete.")
    values = {key: post[key] for key in LIMITS}
    if action == "submit" and not all(value.strip() for value in values.values()):
        return render_attempt(request, row, 400,
                              "Final submission requires code, explanation and validation evidence.", values)
    now = timezone.now()
    update = {**values, "revision": row.revision + 1, "updated_at": now}
    if action == "submit":
        update.update(status="submitted", submitted_at=now)
    # Conditional update prevents lost updates and concurrent replay on both PostgreSQL and SQLite.
    with transaction.atomic():
        changed = scoped.filter(pk=row.pk, revision=row.revision, status="draft").update(**update)
    if changed != 1:
        row.refresh_from_db()
        return render_attempt(request, row, 409, "This draft has changed. Your request was not saved.")
    return redirect(NS + "ds201_lab_attempt", attempt_id=row.pk)
