"""FED101 public teaching and private, versioned formative/practical activity.

No participant code is executed by Django. Browser preview is not an official
grade. Existing learning models are namespaced by FED101 revision and lesson.
"""
from functools import lru_cache
import hashlib
import json
from pathlib import Path

from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.views.decorators.cache import never_cache
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_safe, require_http_methods

from users.access import learning_access
from .activity_views import valid_evidence
from .fed101_teaching import teaching_catalogue
from .fed101_clarity import clarity_catalogue
from .fed101_studio_v23 import interactive_catalogue
from .fed101_html_studio import studio_catalogue
from .models import FoundationPracticeAttempt, LessonSubmission
from .public_learning import enabled as public_enabled, flag, indexable, origin

ROOT = Path(__file__).with_name("fed101_content")
TITLE = "FED101 — Front-End Development Foundations"
CAPSTONE = "P01"
PASS_MARK = 70
PRACTICE_MARK = 3
LAB_KEY = "fed101-lab"


def enabled():
    return public_enabled() and flag("BIH_FED101_ENABLED")


def is_indexable(request):
    return enabled() and flag("BIH_FED101_INDEX") and indexable(request)


@lru_cache(maxsize=1)
def catalogue():
    raw = (ROOT / "curriculum.json").read_bytes()
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    if hashlib.sha256(raw).hexdigest() != manifest["sha256"]:
        raise ValueError("FED101 public curriculum checksum mismatch")
    data = json.loads(raw)
    units = data["units"]
    if (len(units) != manifest["units"] or len(data["modules"]) != manifest["modules"] or
            len({u["code"] for u in units}) != len(units) or len({u["slug"] for u in units}) != len(units) or
            units[-1]["code"] != CAPSTONE or sum("source_level" in u for u in units) != 19):
        raise ValueError("Invalid FED101 curriculum")
    return data


@lru_cache(maxsize=1)
def practice_catalogue():
    raw = (ROOT / "practice.json").read_bytes()
    questions = json.loads(raw)
    curriculum = (ROOT / "curriculum.json").read_bytes()
    if set(questions) != {r["code"] for r in catalogue()["units"]}:
        raise ValueError("Invalid FED101 practice coverage")
    for items in questions.values():
        if len(items) != 4 or any(len(q["options"]) != 3 or q["answer"] not in (0, 1, 2) for q in items):
            raise ValueError("Invalid FED101 practice options")
    # The original curriculum and practice contract participate in immutable identity.
    # Supplemental public teaching editions must not change this revision.
    revision = "fed101-" + hashlib.sha256(curriculum + b"\0" + raw).hexdigest()[:32]
    return revision, questions


def lesson_route(row=None):
    return (reverse("public_learning:fed101_lesson", args=[row["slug"]]) if row else
            reverse("public_learning:fed101_home"))


def lab_route(row=None):
    return (reverse("public_learning:fed101_lab", args=[row["slug"]]) if row else
            reverse("public_learning:fed101_workspace"))


def public_paths():
    return {lesson_route(), *(lesson_route(row) for row in catalogue()["units"])} if enabled() else set()


def check_host(request):
    from users.learning_library import is_learning_host
    if not enabled() or not is_learning_host(request):
        raise Http404


def find_unit(key):
    row = next((row for row in catalogue()["units"] if row["slug"] == key), None)
    if row is None:
        raise Http404
    return row


def modules_with_links():
    data = catalogue()
    return [{**module, "units": [{**row, "url": lesson_route(row), "lab_url": lab_route(row)}
                                  for row in data["units"] if row["module"] == module["code"]]}
            for module in data["modules"]]


def render_page(request, template, context, index=False, status=200):
    response = render(request, template, {
        "course_title": TITLE, "home_url": lesson_route(), "workspace_url": lab_route(),
        "runner_url": reverse("public_learning:fed101_runner"), **context,
    }, status=status)
    if not index:
        response["X-Robots-Tag"] = "noindex, nofollow"
    response["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
        "frame-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; "
        "form-action 'self'; frame-ancestors 'none';"
    )
    return response


@never_cache
@require_safe
def classroom(request, key=None):
    check_host(request)
    data = catalogue()
    row = find_unit(key) if key else None
    index = is_indexable(request)
    rows = data["units"]
    i = rows.index(row) if row else -1
    teaching = teaching_catalogue()
    studio = studio_catalogue()["units"].get(row["code"]) if row and row["module"] == "01" else None
    modules = modules_with_links()
    module_label = next(
        (f"Module {module['code']} — {module['title']}" for module in modules
         if row and module["code"] == row["module"]), "Course overview"
    )
    def navigation(item):
        return {"url": lesson_route(item), "title": item["title"] if item else "Course overview"}

    return render_page(request, "fed101/classroom.html", {
        "title": row["title"] if row else TITLE, "row": row, "modules": modules,
        "public_classroom_v13": True, "module_label": module_label,
        "search_summary": row["outcome"] if row else "Study HTML, CSS, JavaScript, browser APIs and Git through 22 lessons and laboratories.",
        "guest_canonical": origin() + request.path if index else "",
        "teaching": teaching["units"][row["code"]] if row else None,
        "teaching_version": teaching["teaching_version"],
        "clarity": clarity_catalogue()["units"][row["code"]] if row else None,
        "interactive": interactive_catalogue()["units"][row["code"]] if row else None,
        "studio": studio,
        "summary": row["outcome"] if row else "Study HTML, CSS, JavaScript, browser APIs and Git through 22 lessons and laboratories.",
        "canonical": origin() + request.path if index else "",
        "following": navigation(rows[i+1]) if i+1 < len(rows) else {"url": lab_route(), "title": "Competence workspace"},
        "previous": navigation(rows[i-1] if i > 0 else None) if row else None,
        "lab_url": lab_route(row),
    }, index=index)


@never_cache
@require_safe
@xframe_options_sameorigin
def runner(request):
    check_host(request)
    mode = request.GET.get("mode")
    html_studio = mode in {"html-studio", "css-studio"}
    template = "fed101/js_studio_runner.html" if mode == "javascript-studio" else (
        "fed101/html_studio_runner.html" if html_studio else "fed101/runner.html")
    response = render(request, template)
    response["X-Robots-Tag"] = "noindex, nofollow"
    response["Content-Security-Policy"] = (
        "default-src 'none'; script-src 'self' 'unsafe-eval'; style-src 'unsafe-inline'; "
        "img-src data: blob:; connect-src 'none'; frame-src 'none'; "
        "object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'self'; sandbox allow-scripts"
    )
    if html_studio:
        # No learner JavaScript, network, forms, nested frames or same-origin access.
        response["Content-Security-Policy"] = (
            "default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; "
            "img-src data:; connect-src 'none'; frame-src 'none'; "
            "object-src 'none'; base-uri 'none'; form-action 'none'; "
            "frame-ancestors 'self'; sandbox allow-scripts"
        )
    response["Referrer-Policy"] = "no-referrer"
    return response


def lesson_key(row):
    return "fed101-" + row["slug"]


def graded_pass(grade):
    return bool(grade and grade.total >= PASS_MARK and grade.practical >= 36
                and grade.defence >= 18 and grade.documentation >= 6
                and grade.grader_id and grade.grader_id != grade.submission.user_id)


def snapshot(user):
    version, _ = practice_catalogue()
    mastered = set(FoundationPracticeAttempt.objects.filter(
        user=user, version=version, correct__gte=PRACTICE_MARK, total=4
    ).values_list("unit", flat=True))
    records = {r.lesson_key: r for r in LessonSubmission.objects.filter(
        user=user, revision=version, lesson_key__startswith="fed101-", activity_key__startswith=LAB_KEY
    ).prefetch_related("grades").order_by("pk")}
    result = []
    for row in catalogue()["units"]:
        record = records.get(lesson_key(row))
        grade = next(iter(record.grades.all()), None) if record else None
        result.append({"row": row, "mastered": row["code"] in mastered, "record": record,
                       "grade": grade, "passed": bool(record and record.status == "submitted" and graded_pass(grade)),
                       "lab_url": lab_route(row), "lesson_url": lesson_route(row)})
    return result


def all_passed(items):
    return all(x["mastered"] and x["passed"] for x in items)


def question_rows(user, version, questions):
    # Options are presented in a stable per-user order. Correct values are not rendered.
    result = []
    for i, q in enumerate(questions):
        indices = sorted(range(3), key=lambda j: salted_hmac(
            "fed101-practice-order", f"{user.pk}:{version}:{i}:{q['prompt']}:{j}").hexdigest())
        result.append({"name": f"q{i}", "prompt": q["prompt"],
                       "options": [{"value": p, "label": q["options"][j]} for p,j in enumerate(indices)],
                       "order": indices, "explanation": q["explanation"]})
    return result


def submitted_code(request, row):
    fields = {key: request.POST.get(key, "") for key in ("html", "css", "js", "reflection")}
    evidence = request.POST.get("evidence", "").strip()
    if not fields["html"].strip() or not fields["reflection"].strip():
        return None, None
    if any(len(fields[k]) > limit for k,limit in (("html",6000),("css",4000),("js",6000),("reflection",3500))):
        return None, None
    if ((row["code"] in {"G01",CAPSTONE} and not evidence) or not valid_evidence(evidence)):
        return None, None
    answer = json.dumps(fields, ensure_ascii=False, indent=2)
    if len(answer) > 16000:
        return None, None
    return answer, evidence


@learning_access
@never_cache
@require_safe
def workspace(request):
    check_host(request)
    items = snapshot(request.user)
    return render_page(request, "fed101/workspace.html", {
        "title": "FED101 competence workspace", "items": items,
        "mastered_count": sum(x["mastered"] for x in items),
        "passed_count": sum(x["passed"] for x in items),
        "qualified": all_passed(items), "capstone_ready": all_passed(items[:-1]),
    })


@learning_access
@never_cache
@require_http_methods(["GET", "POST"])
def laboratory(request, key):
    check_host(request)
    row = find_unit(key)
    version, bank = practice_catalogue()
    questions = question_rows(request.user, version, bank[row["code"]])
    items = snapshot(request.user)
    state = next(x for x in items if x["row"]["code"] == row["code"])
    locked = row["code"] == CAPSTONE and not all_passed(items[:-1])
    if request.method == "POST":
        if request.POST.get("revision") != version:
            return HttpResponseBadRequest("Course revision changed. Reload before submitting.")
        action = request.POST.get("action")
        if locked:
            raise PermissionDenied("Complete the preceding knowledge practice and reviewed laboratories first.")
        if action == "practice":
            answers = {}
            for i,q in enumerate(questions):
                selected = request.POST.getlist(q["name"])
                if len(selected) != 1 or selected[0] not in ("0","1","2"):
                    return HttpResponseBadRequest("Answer all four questions.")
                answers[q["name"]] = q["order"][int(selected[0])]
            correct = sum(answers[f"q{i}"] == q["answer"] for i,q in enumerate(bank[row["code"]]))
            FoundationPracticeAttempt.objects.create(user=request.user, version=version, unit=row["code"],
                answers=answers, correct=correct, total=len(questions))
        elif action == "submit":
            if not state["mastered"]:
                raise PermissionDenied("Complete knowledge practice first.")
            answer, evidence = submitted_code(request, row)
            if answer is None:
                return HttpResponseBadRequest("Include HTML and a reflection, obey field limits, and provide valid GitHub evidence (required for Git and capstone).")
            # Allow reviewed failures to be reassessed without overwriting either
            # evidence or prior marks. A pending or passed current attempt is final.
            try:
                with transaction.atomic():
                    previous = list(LessonSubmission.objects.select_for_update().filter(
                        user=request.user, revision=version, lesson_key=lesson_key(row),
                        activity_key__startswith=LAB_KEY).order_by("pk"))
                    if previous:
                        last = previous[-1]
                        grade = last.grades.first()
                        if not grade or graded_pass(grade) or not grade.grader_id or grade.grader_id == request.user.pk:
                            return HttpResponseBadRequest("Current submission is awaiting review or has already passed.")
                    attempt_number = len(previous) + 1
                    activity = LAB_KEY if attempt_number == 1 else f"{LAB_KEY}-{attempt_number}"
                    LessonSubmission.objects.create(
                        user=request.user, revision=version, lesson_key=lesson_key(row), activity_key=activity,
                        activity_title=f"FED101 independent lab ({attempt_number}) — " + row["title"],
                        lesson_title=TITLE + " / " + row["title"], answer=answer, evidence_url=evidence,
                        status="submitted", submitted_at=timezone.now())
            except IntegrityError:
                return HttpResponseBadRequest("Submission already exists; reload the workspace.")
        else:
            return HttpResponseBadRequest("Unknown activity.")
        return redirect(lab_route(row))
    latest = FoundationPracticeAttempt.objects.filter(user=request.user, version=version, unit=row["code"]).first()
    # Only show explanations after a submitted formative attempt; no answer key in public lessons.
    public_questions = [{k:v for k,v in q.items() if k not in {"order","explanation"}} for q in questions]
    feedback = []
    if latest:
        feedback = [{"prompt":q["prompt"], "correct":latest.answers.get(f"q{i}") == bank[row["code"]][i]["answer"],
                    "explanation":q["explanation"]} for i,q in enumerate(questions)]
    return render_page(request, "fed101/laboratory.html", {
        "title":row["title"] + " — Laboratory", "row":row, "state":state, "locked":locked, "revision":version,
        "may_submit":state["mastered"] and (not state["record"] or bool(state["grade"] and not state["passed"] and state["grade"].grader_id and state["grade"].grader_id != request.user.pk)),
        "questions":public_questions, "latest":latest, "feedback":feedback, "lesson_url":lesson_route(row),
        "starter":{"html":"<main>\n  <h1>Your project</h1>\n</main>","css":"/* Add your styles */","js":"// Add your behaviour"},
        "rubric":"Practical /60 · Technical defence /30 · Documentation /10. Pass: at least 70/100 and 60% in each dimension.",
    })
