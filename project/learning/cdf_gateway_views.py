"""Protected CDF gateway pilot. Default off; no legacy grade writes."""
from datetime import timedelta
import uuid
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.http import Http404, HttpResponseBadRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods, require_safe
from users.access import is_participant, is_assessor, unrestricted_learning, learning_study_path
from users.learning_library import is_learning_host
from .public_learning import enabled, flag
from .cdf_gateway import eligibility, SECTIONS, qualification
from .models import CDFGatewayTheoryAttempt, CDFGatewayTheoryGrade
from .cdf_gateway_theory import VERSION, DURATION_MINUTES, issue_questions, parse_answers, parse_grade

def gate(request):
    if not is_learning_host(request) or not enabled() or not flag("BIH_CDF_GATEWAY_PILOT_ENABLED"):
        raise Http404

def participant(request):
    gate(request)
    if not is_participant(request.user) or learning_study_path(request.user) not in {"DS", "DE"}:
        raise PermissionDenied

def learner(request):
    participant(request)
    if not eligibility(request.user)["eligible"]:
        raise PermissionDenied("Master all 34 practice sets and officially pass all labs and phases.")

def reviewer(request):
    gate(request)
    # Restrict the initial pilot to active superusers; delegated assessor
    # assignment and scope are a subsequent release gate.
    if not unrestricted_learning(request.user):
        raise PermissionDenied

@never_cache
@require_safe
def dashboard(request):
    participant(request)
    checks = eligibility(request.user)
    attempt = CDFGatewayTheoryAttempt.objects.filter(user=request.user, version=VERSION).first()
    result = official_result(attempt) if attempt else None
    from .cdf_gateway_results import official_marks
    from .models import CDFGatewaySectionAttempt
    marks = official_marks(request.user)
    attempts = {r.section:r.status for r in CDFGatewaySectionAttempt.objects.filter(user=request.user,version=VERSION)}
    section_rows = [{"key":k,"name":n,"maximum":m,"minimum":lo,"minutes":t,"mark":marks.get(k),"status":attempts.get(k,"Not started")} for k,n,m,lo,t in SECTIONS]
    return private_render(request, "cdf_gateway_dashboard.html", {
        "checks": checks, "sections": section_rows, "summary": qualification(marks, checks["eligible"]),
        "theory_result": result,
    })

def private_render(request, template, context):
    response = render(request, template, context)
    response["X-Robots-Tag"] = "noindex, nofollow, noarchive"
    # Keep same-origin form POST Origin/Referer usable for Django CSRF.
    # External destinations still receive no referrer; the opaque runtime
    # iframe has its own stricter no-referrer policy.
    response["Referrer-Policy"] = "same-origin"
    return response

def now():
    return timezone.now()

def question_rows(attempt):
    return [{**q, "answer": attempt.answers.get(q["key"], "")} for q in attempt.questions]

def official_result(attempt):
    # Only marks and feedback, never the private rubric.
    return CDFGatewayTheoryGrade.objects.filter(attempt=attempt).values("marks", "total", "feedback").first()

@never_cache
@csrf_protect
@require_http_methods(["GET", "POST"])
def entry(request):
    learner(request)
    if request.method == "GET":
        current = CDFGatewayTheoryAttempt.objects.filter(user=request.user, version=VERSION).values("id").first()
        if current:
            return redirect("learning:cdf_gateway_theory_attempt", attempt_id=current["id"])
        return private_render(request, "cdf_gateway_theory.html", {"entry":True})
    if request.POST.get("action") != "start":
        return HttpResponseBadRequest("Explicit start required.")
    # PostgreSQL user lock serialises issuance; unique constraint is also
    # enforced in the database. No new attempts may be started by refreshing.
    with transaction.atomic():
        get_user_model().objects.select_for_update().get(pk=request.user.pk)
        current = CDFGatewayTheoryAttempt.objects.filter(user=request.user, version=VERSION).first()
        if not current:
            ident = uuid.uuid4()
            prompts, rubric = issue_questions(request.user.pk, ident)
            started = now()
            current = CDFGatewayTheoryAttempt.objects.create(
                id=ident, user=request.user, version=VERSION, questions=prompts,
                reviewer_rubric=rubric, started_at=started,
                deadline=started+timedelta(minutes=DURATION_MINUTES))
    return redirect("learning:cdf_gateway_theory_attempt", attempt_id=current.pk)

@never_cache
@csrf_protect
@require_http_methods(["GET", "POST"])
def attempt_view(request, attempt_id):
    learner(request)
    if request.method == "POST":
        action = request.POST.get("action")
        if action not in {"save", "submit", "finalise_expired"}:
            return HttpResponseBadRequest("Invalid action.")
        with transaction.atomic():
            row = get_object_or_404(CDFGatewayTheoryAttempt.objects.select_for_update(), pk=attempt_id, user=request.user, version=VERSION)
            current = now()
            if row.status != "open":
                return HttpResponse("Attempt is locked.", status=409)
            if current >= row.deadline:
                # Late POST payload is never accepted. Preserve last saved draft.
                row.status, row.submitted_at = "expired", row.deadline
                row.save(update_fields=["status", "submitted_at"])
                return redirect("learning:cdf_gateway_theory_attempt", attempt_id=row.pk)
            if action == "finalise_expired":
                return HttpResponseBadRequest("Deadline has not passed.")
            if request.POST.getlist("revision") != [str(row.revision)]:
                return HttpResponse("Stale form. Reload the current saved responses.", status=409)
            try:
                answers = parse_answers(request.POST)
            except ValueError as exc:
                return HttpResponseBadRequest(str(exc))
            row.answers = answers
            row.revision += 1
            fields = ["answers", "revision"]
            if action == "submit":
                row.status, row.submitted_at = "submitted", current
                fields.extend(["status", "submitted_at"])
            row.save(update_fields=fields)
        return redirect("learning:cdf_gateway_theory_attempt", attempt_id=attempt_id)
    row = get_object_or_404(CDFGatewayTheoryAttempt, pk=attempt_id, user=request.user, version=VERSION)
    expired = row.status == "expired" or (row.status == "open" and now() >= row.deadline)
    remaining = max(0, int((row.deadline-now()).total_seconds()))
    return private_render(request, "cdf_gateway_theory.html", {
        "questions":question_rows(row), "deadline":row.deadline, "remaining":remaining,
        "revision":row.revision, "editable":row.status=="open" and not expired,
        "needs_finalise":row.status=="open" and expired,
        "expired":expired, "result":official_result(row),
    })

@never_cache
@require_safe
def review_queue(request):
    reviewer(request)
    rows = (CDFGatewayTheoryAttempt.objects.filter(version=VERSION, official_grade__isnull=True)
            .filter(Q(status__in=["submitted","expired"]) | Q(status="open", deadline__lte=now()))
            .exclude(user=request.user).order_by("deadline", "pk").values("id","deadline","status")[:100])
    return private_render(request, "cdf_gateway_theory_review.html", {"queue":rows})

@never_cache
@csrf_protect
@require_http_methods(["GET", "POST"])
def review_attempt(request, attempt_id):
    reviewer(request)
    with transaction.atomic():
        queryset = CDFGatewayTheoryAttempt.objects.select_for_update() if request.method=="POST" else CDFGatewayTheoryAttempt.objects
        row = get_object_or_404(queryset.exclude(user=request.user), pk=attempt_id, version=VERSION)
        expired = row.status=="open" and now()>=row.deadline
        if row.status=="open" and not expired:
            raise PermissionDenied("Review is available only after submission or deadline.")
        result = official_result(row)
        if request.method=="POST":
            if result is not None:
                return HttpResponse("An official mark already exists.", status=409)
            try:
                marks, feedback = parse_grade(request.POST)
            except ValueError as exc:
                return HttpResponseBadRequest(str(exc))
            if expired:
                row.status, row.submitted_at = "expired", row.deadline
                row.save(update_fields=["status", "submitted_at"])
            CDFGatewayTheoryGrade.objects.create(attempt=row, reviewer=request.user,
                marks=marks, total=sum(marks.values()), feedback=feedback)
            return redirect("learning:cdf_gateway_theory_review", attempt_id=row.pk)
    rubric = {r["key"]:r["criterion"] for r in row.reviewer_rubric}
    questions = [{**q, "criterion":rubric[q["key"]]} for q in question_rows(row)]
    return private_render(request, "cdf_gateway_theory_review.html", {"questions":questions, "result":result,
        "candidate_id":row.user_id, "deadline":row.deadline})
