"""Protected practical gateway pilot. Disabled by default; no DS201 progression."""
from datetime import timedelta
import uuid
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.http import Http404, HttpResponseBadRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods, require_safe
from users.access import is_participant, is_assessor, unrestricted_learning, learning_study_path
from users.learning_library import is_learning_host
from .public_learning import enabled, flag
from .prerequisites import participant_foundation
from .ds101_competency import module_verified
from .models import GatewayPracticalAttempt, GatewayPracticalGrade
from .python_views import studio_response
from .ds101_gateway_practical import VERSION, DURATION_MINUTES, issue_tasks, parse_answers, parse_grade

def gate(request):
    if not is_learning_host(request) or not enabled() or not flag("BIH_DS101_GATEWAY_PRACTICAL_ENABLED"):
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

def private_render(request, template, context):
    response = studio_response(request, template, {**context,"empty_cases":[]})
    response["Content-Security-Policy"] = response["Content-Security-Policy"].replace("img-src 'self'", "img-src 'self' blob:")
    response["X-Robots-Tag"] = "noindex, nofollow, noarchive"
    # Keep same-origin form POST Origin/Referer usable for Django CSRF.
    # External destinations still receive no referrer; the opaque runtime
    # iframe has its own stricter no-referrer policy.
    response["Referrer-Policy"] = "same-origin"
    return response

def now():
    return timezone.now()

def question_rows(attempt):
    return [{**q, "answer": attempt.answers.get(q["key"], {"code":q["starter"],"explanation":"","evidence":""}),
             "editor_id":q["key"]+"-editor", "cases_id":q["key"]+"-cases", "fixture_id":q["key"]+"-fixture",
             "studio_id":q["key"]+"-studio"} for q in attempt.questions]

def official_result(attempt):
    # Only marks and feedback, never the private rubric.
    return GatewayPracticalGrade.objects.filter(attempt=attempt).values("marks", "total", "feedback").first()

@never_cache
@csrf_protect
@require_http_methods(["GET", "POST"])
def entry(request):
    learner(request)
    if request.method == "GET":
        current = GatewayPracticalAttempt.objects.filter(user=request.user, version=VERSION).values("id").first()
        if current:
            return redirect("public_learning:ds101_gateway_practical_attempt", attempt_id=current["id"])
        return private_render(request, "ds101_gateway_practical.html", {"entry":True})
    if request.POST.get("action") != "start":
        return HttpResponseBadRequest("Explicit start required.")
    # PostgreSQL user lock serialises issuance; unique constraint is also
    # enforced in the database. No new attempts may be started by refreshing.
    with transaction.atomic():
        get_user_model().objects.select_for_update().get(pk=request.user.pk)
        current = GatewayPracticalAttempt.objects.filter(user=request.user, version=VERSION).first()
        if not current:
            ident = uuid.uuid4()
            prompts, rubric = issue_tasks(request.user.pk, ident)
            started = now()
            current = GatewayPracticalAttempt.objects.create(
                id=ident, user=request.user, version=VERSION, questions=prompts,
                reviewer_rubric=rubric, started_at=started,
                deadline=started+timedelta(minutes=DURATION_MINUTES))
    return redirect("public_learning:ds101_gateway_practical_attempt", attempt_id=current.pk)

@never_cache
@csrf_protect
@require_http_methods(["GET", "POST"])
def attempt_view(request, attempt_id):
    learner(request)
    if request.method == "POST":
        action = request.POST.get("action")
        if action not in {"save", "autosave", "submit", "finalise_expired"}:
            return HttpResponseBadRequest("Invalid action.")
        with transaction.atomic():
            row = get_object_or_404(GatewayPracticalAttempt.objects.select_for_update(), pk=attempt_id, user=request.user, version=VERSION)
            current = now()
            if row.status != "open":
                return HttpResponse("Attempt is locked.", status=409)
            if current >= row.deadline:
                # Late POST payload is never accepted. Preserve last saved draft.
                row.status, row.submitted_at = "expired", row.deadline
                row.save(update_fields=["status", "submitted_at"])
                if action == "autosave":
                    return JsonResponse({"locked":True}, status=409)
                return redirect("public_learning:ds101_gateway_practical_attempt", attempt_id=row.pk)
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
            if action == "autosave":
                return JsonResponse({"revision":row.revision,"saved_at":current.isoformat()})
        return redirect("public_learning:ds101_gateway_practical_attempt", attempt_id=attempt_id)
    row = get_object_or_404(GatewayPracticalAttempt, pk=attempt_id, user=request.user, version=VERSION)
    expired = row.status == "expired" or (row.status == "open" and now() >= row.deadline)
    remaining = max(0, int((row.deadline-now()).total_seconds()))
    return private_render(request, "ds101_gateway_practical.html", {
        "questions":question_rows(row), "deadline":row.deadline, "remaining":remaining,
        "revision":row.revision, "editable":row.status=="open" and not expired,
        "needs_finalise":row.status=="open" and expired,
        "expired":expired, "result":official_result(row),
    })

@never_cache
@require_safe
def review_queue(request):
    reviewer(request)
    rows = (GatewayPracticalAttempt.objects.filter(version=VERSION, official_grade__isnull=True)
            .filter(Q(status__in=["submitted","expired"]) | Q(status="open", deadline__lte=now()))
            .exclude(user=request.user).order_by("deadline", "pk").values("id","deadline","status")[:100])
    return private_render(request, "ds101_gateway_practical_review.html", {"queue":rows})

@never_cache
@csrf_protect
@require_http_methods(["GET", "POST"])
def review_attempt(request, attempt_id):
    reviewer(request)
    with transaction.atomic():
        queryset = GatewayPracticalAttempt.objects.select_for_update() if request.method=="POST" else GatewayPracticalAttempt.objects
        row = get_object_or_404(queryset.exclude(user=request.user), pk=attempt_id, version=VERSION)
        expired = row.status=="open" and now()>=row.deadline
        if row.status=="open" and not expired:
            raise PermissionDenied("Review is available only after submission or deadline.")
        result = official_result(row)
        if request.method=="POST":
            if result is not None:
                return HttpResponse("An official mark already exists.", status=409)
            try:
                marks, feedback, verification = parse_grade(request.POST)
            except ValueError as exc:
                return HttpResponseBadRequest(str(exc))
            if expired:
                row.status, row.submitted_at = "expired", row.deadline
                row.save(update_fields=["status", "submitted_at"])
            GatewayPracticalGrade.objects.create(attempt=row, reviewer=request.user,
                marks=marks, total=sum(sum(v.values()) for v in marks.values()), feedback=feedback, verification=verification)
            return redirect("public_learning:ds101_gateway_practical_review", attempt_id=row.pk)
    rubric = {r["key"]:r for r in row.reviewer_rubric}
    questions = [{**q, "review":rubric[q["key"]], "issued_fixture":q["fixture"],
                  "fixture":rubric[q["key"]]["fixture"]} for q in question_rows(row)]
    return private_render(request, "ds101_gateway_practical_review.html", {"questions":questions, "result":result,
        "candidate_id":row.user_id, "deadline":row.deadline})
