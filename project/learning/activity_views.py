"""Private activity persistence and administrator submission inbox."""
import re
from urllib.parse import urlsplit

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from users.access import approved_participant, administrator_required
from .catalog import find_lesson, available_items
from .models import LessonReview, LessonChecklist, LessonSubmission, PythonExercise
from .reader import render_lesson
from .prerequisites import participant_foundation, locked, archived_foundation
from .source import lesson_markdown, SourceUnavailable


def activity_scope(request, key):
    revision, item = find_lesson(key, request.user.user_registration_table.study_path)
    if item is None:
        raise Http404
    if archived_foundation(item) or locked(item, participant_foundation(request.user)):
        raise PermissionDenied("Common Data Foundations required.")
    if request.POST.get("revision") != revision:
        return revision, item, None, JsonResponse({"error": "Lesson version changed. Reload the lesson."}, status=409)
    if not LessonReview.objects.filter(lesson_key=key, revision=revision, status="published").exists():
        raise PermissionDenied
    try:
        raw = lesson_markdown(item.get("source_revision", revision), item.get("source_path", item["path"]), item["sha"], item["size"])
        activities = render_lesson(raw, item, revision, {})
    except SourceUnavailable:
        return revision, item, None, JsonResponse({"error": "Source unavailable. Nothing was saved."}, status=503)
    return revision, item, activities, None


def lock_review(key, revision):
    if not LessonReview.objects.select_for_update().filter(lesson_key=key, revision=revision, status="published").first():
        raise PermissionDenied


def lesson_return(key, fragment=""):
    return redirect(reverse("learning:lesson", args=[key]) + fragment)


@approved_participant
@never_cache
@require_POST
def save_checklist(request, key):
    revision, _, activities, error = activity_scope(request, key)
    if error:
        return error
    allowed = {check["key"] for check in activities["checks"]}
    action = request.POST.get("action")
    scope = {"user": request.user, "lesson_key": key, "revision": revision}
    with transaction.atomic():
        lock_review(key, revision)
        if action == "toggle":
            activity_key, state = request.POST.get("activity_key"), request.POST.get("state")
            if activity_key not in allowed or state not in {"0", "1"}:
                return JsonResponse({"error": "Invalid checklist item."}, status=400)
            if state == "1":
                LessonChecklist.objects.get_or_create(**scope, activity_key=activity_key)
            else:
                LessonChecklist.objects.filter(**scope, activity_key=activity_key).delete()
            count = LessonChecklist.objects.filter(**scope, activity_key__in=allowed).count()
            return JsonResponse({"saved": True, "checked": state == "1", "count": count, "total": len(allowed)})
        if action != "save_all":
            return JsonResponse({"error": "Invalid action."}, status=400)
        selected = set(request.POST.getlist("checked"))
        if not selected <= allowed:
            return JsonResponse({"error": "Invalid checklist item."}, status=400)
        LessonChecklist.objects.filter(**scope, activity_key__in=allowed-selected).delete()
        for activity_key in selected:
            LessonChecklist.objects.get_or_create(**scope, activity_key=activity_key)
    messages.success(request, "Checklist saved.")
    return lesson_return(key, "#study-note")


def valid_evidence(url):
    if not url:
        return True
    if len(url) > 500 or any(ord(c) < 33 or c == "\\" for c in url):
        return False
    try:
        parsed = urlsplit(url)
        parts = parsed.path.strip("/").split("/")
        return (parsed.scheme == "https" and parsed.hostname == "github.com" and
                not parsed.username and not parsed.password and parsed.port is None and
                len(parts) >= 2 and all(re.fullmatch(r"[A-Za-z0-9_.-]+", part) and part not in {".", ".."} for part in parts)
                and not parsed.query and not parsed.fragment)
    except ValueError:
        return False


@approved_participant
@never_cache
@require_POST
def save_submission(request, key, activity_key):
    revision, item, activities, error = activity_scope(request, key)
    if error:
        return error
    activity = next((task for task in activities["tasks"] if task["key"] == activity_key), None)
    if activity is None:
        raise Http404
    action = request.POST.get("action")
    answer, evidence = request.POST.get("answer", ""), request.POST.get("evidence_url", "").strip()
    if action not in {"draft", "submit"} or len(answer) > 16000 or not valid_evidence(evidence):
        return JsonResponse({"error": "Invalid response or GitHub evidence link. Use a valid GitHub repository, commit or pull request URL."}, status=400)
    if action == "submit" and not (answer.strip() or evidence):
        return JsonResponse({"error": "Write an answer or provide GitHub evidence before submitting."}, status=400)
    with transaction.atomic():
        lock_review(key, revision)
        record, _ = LessonSubmission.objects.select_for_update().get_or_create(
            user=request.user, lesson_key=key, revision=revision, activity_key=activity_key,
            defaults={"activity_title": activity["title"], "lesson_title": item["title"][:200]})
        if record.status == "submitted":
            return JsonResponse({"error": "This work has already been submitted and is locked for review."}, status=409)
        exercise = PythonExercise.objects.filter(lesson_key=key, revision=revision, activity_key=activity_key).order_by("-id").first()
        supplied = request.POST.get("exercise_id", "")
        if supplied != (str(exercise.pk) if exercise else ""):
            transaction.set_rollback(True)
            return JsonResponse({"error": "Exercise configuration changed. Reload before saving."}, status=409)
        report = request.POST.get("practice_report", "")
        if len(report) > 4000:
            transaction.set_rollback(True)
            return JsonResponse({"error": "Practice report too large."}, status=400)
        record.python_exercise = exercise
        record.practice_report = report
        record.answer, record.evidence_url = answer, evidence
        if action == "submit":
            record.status, record.submitted_at = "submitted", timezone.now()
        record.save()
    messages.success(request, "Work submitted for review." if action == "submit" else "Draft saved.")
    return lesson_return(key, "#submission-" + activity_key)


@approved_participant
@never_cache
@require_GET
def my_submissions(request):
    revision, items = available_items(request.user.user_registration_table.study_path)
    published = set(LessonReview.objects.filter(revision=revision, status="published").values_list("lesson_key", flat=True))
    gate = participant_foundation(request.user)
    current = {item["key"] for item in items if not locked(item, gate) and not archived_foundation(item)} & published
    records = list(LessonSubmission.objects.filter(user=request.user).order_by("-updated_at")[:200])
    if request.user.user_registration_table.study_path in {"DS","DE"}:
        from .foundation_v3 import snapshot
        links={record.pk:reverse("learning:foundation_v3",args=[unit["key"]])+"?stage="+("results" if record.status=="submitted" else "lab")
               for unit in snapshot(request.user) if unit["unlocked"] for record in unit["attempts"] if record==unit["record"]}
        for record in records:
            record.foundation_url=links.get(record.pk)
    return render(request, "lesson_submissions_list.html", {"records": records, "current": current, "revision": revision, "inbox": False})


@administrator_required
@never_cache
@require_GET
def submission_inbox(request):
    # Administrators see submitted evidence only, never learners' private drafts.
    records = LessonSubmission.objects.filter(status="submitted").select_related("user").order_by("-submitted_at")[:200]
    return render(request, "lesson_submissions_list.html", {"records": records, "inbox": True})
