"""Protected independent industry project; disabled by default."""
from datetime import timedelta
from hashlib import sha256
import json
import uuid

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.http import Http404, HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods, require_safe

from users.access import is_participant, is_assessor, unrestricted_learning, learning_study_path
from users.learning_library import is_learning_host
from .public_learning import enabled, flag, value
from .prerequisites import participant_foundation
from .ds101_competency import module_verified
from .models import GatewayProjectAttempt, GatewayProjectDataset, GatewayProjectGrade
from .python_views import studio_response
from . import ds101_gateway_data as data
from .ds101_gateway_project import VERSION, DURATION_DAYS, rubric_snapshot, parse_submission, parse_grade

def gate(request):
    if not is_learning_host(request) or not enabled() or not flag("BIH_DS101_GATEWAY_PROJECT_ENABLED"):
        raise Http404

def learner(request):
    gate(request)
    if not is_participant(request.user) or learning_study_path(request.user) != "DS":
        raise PermissionDenied
    foundation = participant_foundation(request.user)
    if not foundation or not foundation["passed"] or not all(module_verified(request.user, m) for m in range(1,7)):
        raise PermissionDenied("Verified Common Data Foundations and all six DS101 modules are required.")

def reviewer(request):
    gate(request)
    user = request.user
    if not (unrestricted_learning(user) or (is_participant(user) and is_assessor(user) and learning_study_path(user) == "DS")):
        raise PermissionDenied

def private_headers(response):
    response["X-Robots-Tag"] = "noindex, nofollow, noarchive"
    response["Referrer-Policy"] = "same-origin"
    response["X-Content-Type-Options"] = "nosniff"
    return response

def private_render(request, template, context, status=200):
    return private_headers(studio_response(request, template, context, status=status))

def now():
    return timezone.now()

def owner_row(request, attempt_id, lock=False):
    rows = GatewayProjectAttempt.objects.select_for_update() if lock else GatewayProjectAttempt.objects
    return get_object_or_404(rows, pk=attempt_id, user=request.user, version=VERSION)

def reviewer_row(request, attempt_id, lock=False):
    rows = GatewayProjectAttempt.objects.select_for_update() if lock else GatewayProjectAttempt.objects
    row = get_object_or_404(rows.exclude(user=request.user), pk=attempt_id, version=VERSION)
    if row.status == "open" and now() < row.deadline:
        raise PermissionDenied("Review is available only after submission or deadline.")
    return row

def dataset_metadata(row):
    return GatewayProjectDataset.objects.filter(attempt=row).values("generator_version","archive_sha256").get()

def official_result(row):
    return GatewayProjectGrade.objects.filter(attempt=row).values("marks","total","feedback","repository_verified").first()

def component_rows(row):
    return [{**q, "evidence":row.answers.get("evidence",{}).get(q["key"],"")} for q in row.rubric]

def archive_response(payload, digest, filename):
    payload = bytes(payload)
    if sha256(payload).hexdigest() != digest:
        return private_headers(HttpResponse("Stored dataset integrity check failed.", status=503))
    response = HttpResponse(payload, content_type="application/zip")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response["Content-Length"] = str(len(payload))
    response["X-Dataset-SHA256"] = digest
    return private_headers(response)

@never_cache
@csrf_protect
@require_http_methods(["GET","POST"])
def entry(request):
    learner(request)
    if request.method == "GET":
        current = GatewayProjectAttempt.objects.filter(user=request.user, version=VERSION).values("id").first()
        if current:
            return redirect("public_learning:ds101_gateway_project_attempt", attempt_id=current["id"])
        return private_render(request, "ds101_gateway_project.html", {"entry":True,"components":rubric_snapshot()})
    if request.POST.getlist("action") != ["start"]:
        return HttpResponseBadRequest("Explicit start required.")
    with transaction.atomic():
        get_user_model().objects.select_for_update().get(pk=request.user.pk)
        current = GatewayProjectAttempt.objects.filter(user=request.user, version=VERSION).first()
        if current is None:
            secret = value("BIH_DS101_PROJECT_DATASET_SECRET")
            if not isinstance(secret,str) or len(secret.encode("utf-8")) < 32:
                return private_headers(HttpResponse("Dataset issuance is not configured. Contact BIH administration.", status=503))
            ident = uuid.uuid4()
            # Domain-separated input IDs. Never disclose the generation secret
            # or regenerate a previously issued archive on reload.
            issued = data.generate_for_attempt(secret=secret.encode("utf-8"),participant_id=str(request.user.pk),attempt_id=str(ident)+":issued")
            novel = data.generate_for_attempt(secret=secret.encode("utf-8"),participant_id=str(request.user.pk),attempt_id=str(ident)+":review")
            started = now()
            current = GatewayProjectAttempt.objects.create(
                id=ident,user=request.user,version=VERSION,rubric=rubric_snapshot(),
                started_at=started,deadline=started+timedelta(days=DURATION_DAYS))
            GatewayProjectDataset.objects.create(
                attempt=current,generator_version=data.VERSION,
                learner_archive=issued.learner_archive,archive_sha256=issued.archive_sha256,
                reviewer_evidence=json.loads(issued.reviewer_evidence),
                novel_archive=novel.learner_archive,novel_sha256=novel.archive_sha256,
                novel_evidence=json.loads(novel.reviewer_evidence))
    return redirect("public_learning:ds101_gateway_project_attempt", attempt_id=current.pk)

@never_cache
@require_safe
def download(request, attempt_id):
    learner(request)
    row = owner_row(request, attempt_id)
    dataset = GatewayProjectDataset.objects.filter(attempt=row).values("learner_archive","archive_sha256").get()
    return archive_response(dataset["learner_archive"],dataset["archive_sha256"],"mnandi-issued-data.zip")

@never_cache
@csrf_protect
@require_http_methods(["GET","POST"])
def attempt_view(request, attempt_id):
    learner(request)
    if request.method == "POST":
        action = request.POST.get("action")
        if request.POST.getlist("action") != [action] or action not in {"save","submit","finalise_expired"}:
            return HttpResponseBadRequest("Invalid action.")
        with transaction.atomic():
            row = owner_row(request,attempt_id,lock=True)
            current = now()
            if row.status != "open":
                return HttpResponse("Project is locked.",status=409)
            if current >= row.deadline:
                row.status,row.submitted_at = "expired",row.deadline
                row.save(update_fields=["status","submitted_at"])
                return redirect("public_learning:ds101_gateway_project_attempt",attempt_id=row.pk)
            if action == "finalise_expired":
                return HttpResponseBadRequest("Deadline has not passed.")
            if request.POST.getlist("revision") != [str(row.revision)]:
                return HttpResponse("Stale form. Reload saved evidence.",status=409)
            meta = dataset_metadata(row)
            try:
                answers = parse_submission(request.POST,meta["archive_sha256"],row.rubric,final=action=="submit")
            except ValueError as exc:
                # No invalid evidence is written. Return a clear error.
                return HttpResponseBadRequest(str(exc))
            row.answers = answers
            row.revision += 1
            fields = ["answers","revision"]
            if action == "submit":
                row.status,row.submitted_at = "submitted",current
                fields.extend(["status","submitted_at"])
            row.save(update_fields=fields)
        return redirect("public_learning:ds101_gateway_project_attempt",attempt_id=attempt_id)
    row = owner_row(request,attempt_id)
    expired = row.status=="expired" or (row.status=="open" and now()>=row.deadline)
    return private_render(request,"ds101_gateway_project.html",{
        "attempt_id":row.pk,"components":component_rows(row),"answers":row.answers,
        "dataset":dataset_metadata(row),"deadline":row.deadline,"revision":row.revision,
        "editable":row.status=="open" and not expired,"expired":expired,
        "needs_finalise":row.status=="open" and expired,"result":official_result(row)})

@never_cache
@require_safe
def review_queue(request):
    reviewer(request)
    rows = (GatewayProjectAttempt.objects.filter(version=VERSION,official_grade__isnull=True)
            .filter(Q(status__in=["submitted","expired"])|Q(status="open",deadline__lte=now()))
            .exclude(user=request.user).order_by("deadline","pk").values("id","deadline","status")[:100])
    return private_render(request,"ds101_gateway_project_review.html",{"queue":rows})

@never_cache
@require_safe
def review_download(request,attempt_id,kind):
    reviewer(request)
    row = reviewer_row(request,attempt_id)
    if kind not in {"issued","novel"}:
        raise Http404
    if kind=="issued":
        dataset = GatewayProjectDataset.objects.filter(attempt=row).values("learner_archive","archive_sha256").get()
        return archive_response(dataset["learner_archive"],dataset["archive_sha256"],"mnandi-issued-data.zip")
    dataset = GatewayProjectDataset.objects.filter(attempt=row).values("novel_archive","novel_sha256").get()
    return archive_response(dataset["novel_archive"],dataset["novel_sha256"],"mnandi-review-data.zip")

@never_cache
@csrf_protect
@require_http_methods(["GET","POST"])
def review_attempt(request,attempt_id):
    reviewer(request)
    with transaction.atomic():
        row = reviewer_row(request,attempt_id,lock=request.method=="POST")
        result = official_result(row)
        meta = dataset_metadata(row)
        if request.method=="POST":
            if result is not None:
                return HttpResponse("An official mark already exists.",status=409)
            try:
                marks,verification,feedback,verified = parse_grade(request.POST,row.rubric,row.answers,meta["archive_sha256"])
            except ValueError as exc:
                return HttpResponseBadRequest(str(exc))
            if row.status=="open":
                row.status,row.submitted_at = "expired",row.deadline
                row.save(update_fields=["status","submitted_at"])
            GatewayProjectGrade.objects.create(attempt=row,reviewer=request.user,marks=marks,
                verification=verification,total=sum(marks.values()),feedback=feedback,repository_verified=verified)
            return redirect("public_learning:ds101_gateway_project_review",attempt_id=row.pk)
    private = GatewayProjectDataset.objects.filter(attempt=row).values(
        "reviewer_evidence","novel_evidence","novel_sha256").get()
    grade_details = GatewayProjectGrade.objects.filter(attempt=row).values("verification").first()
    return private_render(request,"ds101_gateway_project_review.html",{
        "attempt_id":row.pk,"components":component_rows(row),"answers":row.answers,
        "candidate_id":row.user_id,"deadline":row.deadline,"status":row.status,
        "dataset":meta,"novel_sha256":private["novel_sha256"],
        "issued_controls":json.dumps(private["reviewer_evidence"],indent=2,sort_keys=True),
        "novel_controls":json.dumps(private["novel_evidence"],indent=2,sort_keys=True),
        "result":result,"grade_details":grade_details})
