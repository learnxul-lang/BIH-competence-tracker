"""Exercise authoring and independently assessed, append-only official marks."""
import json
from pathlib import Path
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods
from users.access import guarded, is_administrator, is_assessor, is_participant, administrator_required
from users.services import audit
from .catalog import find_lesson, DEPARTMENTS
from .models import LessonSubmission, PythonExercise, SubmissionGrade
from .python_assessment import ExerciseForm, GradeForm
from .reader import render_lesson
from .source import lesson_markdown, SourceUnavailable

staff = guarded(lambda user: is_administrator(user) or (is_assessor(user) and is_participant(user)))
runtime_access = guarded(lambda user: is_administrator(user) or is_participant(user))


def studio_response(request, template, context, status=200):
    response = render(request, template, context, status=status)
    response["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self'; frame-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
    return response


@runtime_access
@never_cache
@require_GET
def studio(request):
    return studio_response(request, "python_studio.html", {"cases": [{"name":"Positive values","function":"average","args":[[10,20,30]],"expected":20},{"name":"Negative values","function":"average","args":[[-10,-20]],"expected":-15},{"name":"Single value","function":"average","args":[[7]],"expected":7}], "studio_id": "standalone-studio", "studio_cases_id": "standalone-cases", "python_target": "standalone-code"})


@administrator_required
@never_cache
@require_http_methods(["GET", "POST"])
def configure(request, key, activity_key):
    revision, item = find_lesson(key, administrator=True)
    if item is None:
        raise Http404
    try:
        raw = lesson_markdown(item.get("source_revision", revision), item.get("source_path", item["path"]), item["sha"], item["size"])
    except SourceUnavailable:
        return studio_response(request, "python_configure.html", {"unavailable": True}, status=503)
    activity = next((t for t in render_lesson(raw, item, revision, {})["tasks"] if t["key"] == activity_key), None)
    if activity is None:
        raise Http404
    scope = {"lesson_key": key, "revision": revision, "activity_key": activity_key}
    latest = PythonExercise.objects.filter(**scope).order_by("-id").first()
    from .engineering import tool_language
    initial = {"language": latest.language, "starter": latest.starter, "public_tests": json.dumps(latest.public_tests, indent=2), "assessor_tests": json.dumps(latest.assessor_tests, indent=2), "rubric": latest.rubric} if latest else {"language": tool_language(item["path"]) or "manual"}
    if not latest and item.get("source_revision") == "a38e075d8778f73842f261d4cfce0877743b5b22" and item["path"] == "DATA SCIENCE/Python For Data V2.md":
        # Prefill public draft cases for explicit administrator review; never auto-publish.
        defaults = json.loads(Path(__file__).with_name("foundation_v2_public_exercises.json").read_text(encoding="utf-8"))
        suggested = next((row for row in defaults["exercises"] if row["heading"] == activity["title"]), None)
        if suggested:
            initial.update(language=suggested["language"], starter=suggested["starter"],
                           public_tests=json.dumps(suggested["public_tests"], indent=2),
                           rubric=suggested["rubric"])
    form = ExerciseForm(request.POST if request.method == "POST" else None, initial=initial)
    if request.method == "POST":
        if request.POST.get("revision") != revision:
            return studio_response(request, "python_configure.html", {"unavailable": True}, status=409)
        if form.is_valid():
            with transaction.atomic():
                exercise = PythonExercise.objects.create(**scope, **form.cleaned_data, created_by=request.user)
                audit("python_exercise_created", actor=request.user, detail=str(exercise.pk))
            messages.success(request, "New exercise configuration saved. Existing submitted work retains its original version.")
            return redirect("learning:python_configure", key=key, activity_key=activity_key)
    return studio_response(request, "python_configure.html", {"lesson": item, "activity": activity, "revision": revision, "form": form, "latest": latest})


def permitted_submissions(user):
    rows = LessonSubmission.objects.filter(status="submitted").exclude(user=user).select_related("user", "python_exercise")
    if is_administrator(user):
        return rows
    department = user.user_registration_table.study_path
    if department not in DEPARTMENTS:
        return rows.none()
    return rows.filter(user__user_registration_table__study_path=department)


@staff
@never_cache
@require_GET
def grading_inbox(request):
    return studio_response(request, "python_grading_inbox.html", {"records": permitted_submissions(request.user).order_by("-submitted_at")[:200]})


@staff
@never_cache
@require_http_methods(["GET", "POST"])
def grade_submission(request, submission_id):
    record = get_object_or_404(permitted_submissions(request.user), pk=submission_id)
    exercise = record.python_exercise
    latest = record.grades.first()
    initial = {field: getattr(latest, field) for field in ("practical", "defence", "documentation", "feedback", "test_evidence")} if latest else {}
    form = GradeForm(request.POST if request.method == "POST" else None, initial=initial)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            # Lock the submitted record and recheck access after obtaining the lock.
            record = get_object_or_404(permitted_submissions(request.user).select_for_update(of=("self",)), pk=submission_id)
            current = record.grades.first()
            if request.POST.get("last_grade", "") != (str(current.pk) if current else ""):
                form.add_error(None, "A newer grade exists. Reload before publishing another grade.")
            else:
                grade = SubmissionGrade.objects.create(submission=record, exercise=record.python_exercise, grader=request.user,
                    **{k: form.cleaned_data[k] for k in ("practical", "defence", "documentation", "feedback", "test_evidence")})
                audit("submission_grade_published", actor=request.user, subject=record.user, detail=str(grade.pk))
                messages.success(request, "Grade published; previous grades retained.")
                return redirect("learning:grade_submission", submission_id=record.pk)
    return studio_response(request, "python_grade.html", {"record": record, "exercise": exercise, "latest": latest,
        "form": form, "fed101_review": record.lesson_key.startswith("fed101-"), "cases": (exercise.public_tests + exercise.assessor_tests) if exercise else [],
        "studio_id": "assessor-studio", "studio_cases_id": "assessor-cases", "python_target": "assessor-code",
        "history": record.grades.all()[:50], "language": exercise.language if exercise else "manual"})


@runtime_access
@never_cache
@require_GET
def grade_results(request, submission_id):
    record = get_object_or_404(LessonSubmission.objects.filter(user=request.user, status="submitted"), pk=submission_id)
    from .competence import rubric_dimensions
    from .foundation_v3 import PASS_MARK
    latest = record.grades.first()
    from .fed101 import graded_pass, PASS_MARK as FED101_PASS_MARK
    fed101_review = record.lesson_key.startswith("fed101-")
    return studio_response(request, "python_results.html", {"record": record, "history": record.grades.all()[:50],
        "latest": latest, "dimensions": rubric_dimensions(latest), "fed101_review": fed101_review,
        "fed101_passed": graded_pass(latest) if fed101_review else False, "pass_mark": FED101_PASS_MARK if fed101_review else 75 if record.lesson_key in {"ds101-module-01","ds101-module-02","ds101-module-03","ds101-module-04","ds101-module-05","ds101-module-06"} else PASS_MARK,
        "ds101_threshold": record.lesson_key in {"ds101-module-01","ds101-module-02","ds101-module-03","ds101-module-04","ds101-module-05","ds101-module-06"},
        "ds101_passed": bool(latest and latest.total >= 75 and latest.practical >= 36 and latest.defence >= 18 and latest.documentation >= 6)})
