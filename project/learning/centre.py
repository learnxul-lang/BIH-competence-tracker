from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.utils.safestring import mark_safe
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST, require_http_methods
from users.access import approved_participant, administrator_required, is_administrator, is_participant, learning_access, unrestricted_learning, learning_study_path
from django.contrib.auth.decorators import login_required
from users.services import audit
from .catalog import available_items, find_lesson
from .forms import LessonReviewForm, PersonalLessonForm
from .models import LessonReview, PersonalLesson, LessonChecklist, LessonSubmission, PythonExercise
from .reader import render_lesson, VIDEO_ID
from .engineering import tool_language
from .source import lesson_markdown, video_metadata, SourceUnavailable
from .prerequisites import participant_foundation, locked, archived_foundation


def review_for(key, revision):
    return LessonReview.objects.filter(lesson_key=key, revision=revision).first()


def scoped_items(request, *, administrator=False):
    administrator = administrator or unrestricted_learning(request.user)
    study_path = None if administrator else learning_study_path(request.user)
    return available_items(study_path, administrator=administrator)


def get_item(request, key, *, administrator=False):
    administrator = administrator or unrestricted_learning(request.user)
    study_path = None if administrator else learning_study_path(request.user)
    revision, item = find_lesson(key, study_path, administrator=administrator)
    if item is None:
        raise Http404
    return revision, item


def review_map(revision):
    return {r.lesson_key: r for r in LessonReview.objects.filter(revision=revision)}


def decorate_library(context, user):
    reviews = review_map(context["revision"])
    personal = {r.lesson_key: r for r in PersonalLesson.objects.filter(user=user, revision=context["revision"])}
    gate = participant_foundation(user)
    context["foundation_gate"] = gate
    for group in context["groups"]:
        group["items"] = [dict(item) for item in group["items"] if not archived_foundation(item)]
        for item in group["items"]:
            review = reviews.get(item["key"])
            item["review_status"] = review.status if review else "pending"
            item["personal"] = personal.get(item["key"])
            item["foundation_locked"] = locked(item, gate)
    context["can_review"] = is_administrator(user)
    return context


def reader_response(request, revision, item, *, preview=False, review=None, form=None):
    _, items = scoped_items(request, administrator=preview)
    reviews = review_map(revision)
    gate = None if preview else participant_foundation(request.user)
    if not preview:
        items = [r for r in items if reviews.get(r["key"]) and reviews[r["key"]].status == "published" and not locked(r, gate) and not archived_foundation(r)]
    eligible = {r["path"]: r["key"] for r in items} if not preview else {}
    related = [r for r in items if r["group"] == item["group"]]
    position = next((i for i, r in enumerate(related) if r["key"] == item["key"]), None)
    previous = related[position-1] if position is not None and position > 0 else None
    following = related[position+1] if position is not None and position + 1 < len(related) else None
    # Private administrator previews may inspect videos without publishing the lesson.
    # Participants still require explicit review approval for embedded playback.
    allow_video = bool((preview and is_administrator(request.user) and
                        (not review or review.status != "blocked")) or
                       (not preview and review and review.status == "published" and review.allow_video))
    metadata_route = "learning:review_video_info" if preview else "learning:video_info"
    def card_context(video):
        return {**video, "metadata_url": reverse(metadata_route, args=[item["key"], video["id"]])}
    def video_card(video):
        return render_to_string("lesson_video.html", {"video": card_context(video), "allow_video": allow_video})
    activity_enabled = not preview and bool(review and review.status == "published")
    checked = set()
    submissions = {}
    if activity_enabled:
        checked = set(LessonChecklist.objects.filter(user=request.user, lesson_key=item["key"], revision=revision).values_list("activity_key", flat=True))
        submissions = {record.activity_key: record for record in LessonSubmission.objects.filter(user=request.user, lesson_key=item["key"], revision=revision)}
    exercises = {}
    for exercise in PythonExercise.objects.filter(lesson_key=item["key"], revision=revision).order_by("id"):
        exercises[exercise.activity_key] = exercise
    def activity_card(activity):
        if activity["kind"] == "check":
            return render_to_string("lesson_check.html", {"activity": activity, "enabled": activity_enabled,
                                                           "checked": activity["key"] in checked})
        record = submissions.get(activity["key"])
        exercise = exercises.get(activity["key"])
        if record and record.status == "submitted":
            exercise = record.python_exercise
        return render_to_string("lesson_submission.html", {"activity": activity, "enabled": activity_enabled,
            "record": record, "lesson": item, "revision": revision, "exercise": exercise,
            "public_cases": exercise.public_tests if exercise else [], "can_configure": preview and is_administrator(request.user),
            "python_target": "answer-" + activity["key"], "studio_id": "studio-" + activity["key"],
            "studio_cases_id": "cases-" + activity["key"], "language": exercise.language if exercise else tool_language(item["path"]),
            "grade": record.grades.first() if record and record.status == "submitted" else None}, request=request)
    try:
        markdown = lesson_markdown(item.get("source_revision", revision), item.get("source_path", item["path"]), item["sha"], item["size"])
        rendered = render_lesson(markdown, item, revision, eligible, video_card=video_card if allow_video else None,
                                 activity_card=activity_card, data_foundation_locked=bool(gate and not gate["passed"] and not gate.get("bypass")))
        # Only parser-produced structural HTML with escaped code and validated URLs.
        body = mark_safe(rendered["html"])
        unavailable = False
    except SourceUnavailable:
        rendered = {"videos": [], "remaining_videos": [], "headings": [], "checks": [], "tasks": []}
        body, unavailable = "", True
    personal = None
    if not preview:
        personal = PersonalLesson.objects.filter(user=request.user, lesson_key=item["key"], revision=revision).first()
    if form is None and not preview:
        form = PersonalLessonForm(instance=personal)
    response = render(request, "lesson_reader.html", {
        "lesson": item, "revision": revision, "review": review, "body": body,
        "videos": [card_context(video) for video in rendered["remaining_videos"]], "headings": rendered["headings"],
        "unavailable": unavailable, "preview": preview, "related": related,
        "previous": previous, "following": following, "form": form, "personal": personal,
        "allow_video": allow_video,
        "source_verified": not unavailable, "can_review": is_administrator(request.user),
        "foundation_gate": gate, "activity_enabled": activity_enabled, "check_total": len(rendered["checks"]),
        "check_count": sum(check["key"] in checked for check in rendered["checks"]),
        "task_total": len(rendered["tasks"]),
        "submitted_count": sum(task["key"] in submissions and submissions[task["key"]].status == "submitted" for task in rendered["tasks"]),
    }, status=503 if unavailable and not preview else 200)
    response["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' https://i.ytimg.com; frame-src 'self' https://www.youtube-nocookie.com; connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
    return response


@login_required
@never_cache
@require_GET
def lesson(request, key):
    if is_administrator(request.user):
        revision, item = get_item(request, key, administrator=True)
        review = review_for(key, revision)
        # Administrators can inspect any indexed lesson without changing publication.
        # Only use the participant reader if the account is eligible for it.
        if not review or review.status != "published" or (not unrestricted_learning(request.user) and not is_participant(request.user)):
            return redirect("learning:review_lesson", key=key)
        if not unrestricted_learning(request.user):
            _, scoped = find_lesson(key, learning_study_path(request.user))
            if scoped is None:
                return redirect("learning:review_lesson", key=key)
    elif not is_participant(request.user):
        raise PermissionDenied
    revision, item = get_item(request, key)
    if archived_foundation(item):
        return redirect("learning:foundation_v3_home")
    review = review_for(key, revision)
    if review and review.status == "blocked":
        raise Http404
    gate = participant_foundation(request.user)
    if locked(item, gate):
        if is_administrator(request.user):
            return redirect("learning:review_lesson", key=key)
        return render(request, "foundation_locked.html", {"foundation_gate": gate, "lesson": item}, status=403)
    if not review or review.status != "published":
        return render(request, "lesson_link_only.html", {"lesson": item, "revision": revision})
    return reader_response(request, revision, item, review=review)


@learning_access
@never_cache
@require_POST
def save_lesson(request, key):
    revision, item = get_item(request, key)
    if archived_foundation(item) or locked(item, participant_foundation(request.user)):
        raise PermissionDenied("Common Data Foundations required.")
    if request.POST.get("revision") != revision:
        return JsonResponse({"error": "Lesson version changed. Reload before saving."}, status=409)
    with transaction.atomic():
        review = LessonReview.objects.select_for_update().filter(lesson_key=key, revision=revision, status="published").first()
        if not review:
            raise PermissionDenied
        record, _ = PersonalLesson.objects.select_for_update().get_or_create(user=request.user, lesson_key=key, revision=revision)
        form = PersonalLessonForm(request.POST, instance=record)
        if form.is_valid():
            value = form.save(commit=False)
            value.completed_at = (record.completed_at or timezone.now()) if value.progress == "completed" else None
            value.save()
        else:
            # No empty record or partial write is retained on validation failure.
            transaction.set_rollback(True)
    if form.errors:
        return reader_response(request, revision, item, review=review, form=form)
    messages.success(request, "Your private learning record was saved.")
    return redirect("learning:lesson", key=key)


@learning_access
@never_cache
@require_GET
def saved_lessons(request):
    revision, items = scoped_items(request)
    gate = participant_foundation(request.user)
    items = [item for item in items if not locked(item, gate) and not archived_foundation(item)]
    by_key = {item["key"]: item for item in items}
    reviews = review_map(revision)
    records = PersonalLesson.objects.filter(user=request.user).order_by("-updated_at")
    rows = [{"record": record, "lesson": by_key.get(record.lesson_key),
             "current": record.revision == revision and record.lesson_key in by_key and
                        record.lesson_key in reviews and reviews[record.lesson_key].status == "published"}
            for record in records[:200]]
    return render(request, "saved_lessons.html", {"rows": rows, "revision": revision})


@learning_access
@never_cache
@require_GET
def video_info(request, key, video_id):
    if not VIDEO_ID.fullmatch(video_id):
        raise Http404
    revision, item = get_item(request, key)
    if archived_foundation(item) or locked(item, participant_foundation(request.user)):
        raise PermissionDenied("Common Data Foundations required.")
    review = review_for(key, revision)
    if not review or review.status != "published" or not review.allow_video:
        raise PermissionDenied
    return _video_info(revision, item, video_id)


@administrator_required
@never_cache
@require_GET
def review_video_info(request, key, video_id):
    if not VIDEO_ID.fullmatch(video_id):
        raise Http404
    revision, item = get_item(request, key, administrator=True)
    review = review_for(key, revision)
    if review and review.status == "blocked":
        raise PermissionDenied
    return _video_info(revision, item, video_id)


def _video_info(revision, item, video_id):
    try:
        source = lesson_markdown(item.get("source_revision", revision), item.get("source_path", item["path"]), item["sha"], item["size"])
        videos = render_lesson(source, item, revision, {})["videos"]
    except SourceUnavailable:
        return JsonResponse({"available": False}, status=503)
    if video_id not in {video["id"] for video in videos}:
        raise Http404
    data = video_metadata(video_id)
    # Metadata is a best-effort check, not a guarantee of playback.
    return JsonResponse({"available": bool(data), **(data or {})})


@administrator_required
@never_cache
@require_GET
def reviews(request):
    revision, items = scoped_items(request, administrator=True)
    existing = review_map(revision)
    rows = [{"lesson": item, "review": existing.get(item["key"])} for item in items]
    return render(request, "lesson_reviews.html", {"rows": rows, "revision": revision})


@administrator_required
@never_cache
@require_http_methods(["GET", "POST"])
def review_lesson(request, key):
    revision, item = get_item(request, key, administrator=True)
    existing = review_for(key, revision)
    form = LessonReviewForm(request.POST if request.method == "POST" else None,
                            instance=existing or LessonReview(lesson_key=key, revision=revision))
    if request.method == "POST":
        if request.POST.get("revision") != revision:
            return JsonResponse({"error": "Lesson version changed. Reload before reviewing."}, status=409)
        if form.is_valid():
            data = form.cleaned_data
            if data["status"] == "published":
                try:
                    raw = lesson_markdown(item.get("source_revision", revision), item.get("source_path", item["path"]), item["sha"], item["size"])
                    render_lesson(raw, item, revision, {})
                except SourceUnavailable:
                    form.add_error("status", "Cannot publish while the pinned source is unavailable.")
            if not form.errors:
                with transaction.atomic():
                    review, _ = LessonReview.objects.update_or_create(lesson_key=key, revision=revision,
                        defaults={"status": data["status"], "rights_basis": data["rights_basis"],
                                  "quality_checked": data["quality_checked"], "allow_video": data["allow_video"],
                                  "reviewed_by": request.user})
                    audit("lesson_reviewed", actor=request.user, detail=f"{key[:16]}:{review.status}")
                messages.success(request, "Lesson review saved for this exact source version.")
                if request.POST.get("next_action") == "open_lesson" and review.status == "published":
                    return redirect("learning:lesson", key=key)
                return redirect("learning:reviews")
    return reader_response(request, revision, item, preview=True, review=existing, form=form)
