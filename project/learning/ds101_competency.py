"""DS101 Module 01 competency delivery, isolated from CDF records."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from users.access import learning_access, unrestricted_learning, learning_study_path
from users.learning_library import is_learning_host
from .activity_views import valid_evidence
from .models import FoundationPracticeAttempt, LessonSubmission, PythonExercise
from .prerequisites import participant_foundation
from .public_learning import enabled
from .python_assessment import validate_cases
from .python_views import studio_response

LESSON_KEY = "ds101-module-01"
VERSION = "ds101-m01-v1.1"
PASS_MARK = 75
PRACTICE_MIN = 20

@lru_cache(maxsize=1)
def catalogue():
    raw = Path(__file__).with_name("ds101_competency.json").read_bytes()
    data = json.loads(raw)
    revision = hashlib.sha1(raw, usedforsecurity=False).hexdigest()
    assert len(data["questions"]) == 25
    assert len(data["labs"]) == 4
    for lab in data["labs"]:
        for key in ("public_tests", "assessor_tests"):
            validate_cases(json.dumps(lab[key]))
    return revision, data

def route(activity=None):
    return reverse("public_learning:ds101_activity", args=[activity]) if activity else reverse("public_learning:ds101_competency")

def practice_version(revision):
    return VERSION + "-" + revision[:16]

def option_order(user, revision, question):
    return sorted(range(3), key=lambda i: salted_hmac("ds101-practice-order", f"{user.pk}:{revision}:{question}:{i}").hexdigest())

def current_records(user, revision, activities):
    grouped = {key: [] for key in activities}
    for row in LessonSubmission.objects.filter(user=user, lesson_key=LESSON_KEY, revision=revision).prefetch_related("grades").order_by("id"):
        key = row.activity_key.split("-",1)[0]
        if key in grouped:
            grouped[key].append(row)
    return grouped

def assessment_content(user, revision, attempt=1):
    # Individualised values; no client-supplied seed or answer key.
    n = int(salted_hmac("ds101-m01-assessment", f"{user.pk}:{revision}:{attempt}").hexdigest()[:8], 16)
    stock = 120 + 10 * (n % 9)
    demand = stock + 100 + 10 * (n % 7)
    order = demand - stock - 20 - 10 * (n % 4)
    total = 100 + 20 * (n % 5)
    late = 8 + n % 11
    sample = 10 + 5 * (n % 3)
    defects = 2 + n % 4
    share = 60 + 5 * (n % 7)
    prompts = [
        "1 (8 marks): A clinic wants to understand waiting time. Formulate a measurable question, specify two variables with units, two validation checks and one causal limitation.",
        "2 (8 marks): Classify and justify four tasks: report weekly wait times; investigate delays; forecast next week's wait time; allocate staff to minimise waiting.",
        f"3 (8 marks): A population of 100 components contains 12 defects. A sample of {sample} contains {defects} defects. Identify population and sample, calculate both rates and signed error in percentage points.",
        f"4 (10 marks): Stock {stock}, demand {demand}, order {order}. Calculate shortage, surplus, penalty (R15 shortage, R5 surplus), optimal order and one assumption.",
        f"5 (8 marks): Of {total} deliveries, {late} are late. Calculate on-time rate and additional on-time deliveries within the fixed batch to reach 95%. Compare a rise from 60% to 78% in percentage points and relative percent.",
        f"6 (8 marks): Equal groups have satisfaction rates 85% and 45%. A sample is {share}% completers. Calculate population and sample satisfaction, identify bias and explain pseudonymisation risk.",
    ]
    from math import ceil
    on_time = total - late
    additional = max(0,ceil(total*95/100)-on_time)
    estimate = 100*defects/sample
    shortage = demand-stock-order
    satisfaction = .85*share+.45*(100-share)
    memo = (
        "Written questions /50. Scale verified written mark to practical /60 (multiply by 1.2 and round to nearest integer). "
        "Technical defence /30: independently verify reasoning, interpretation and novel follow-up. "
        "Documentation and live modification /10: clarity, reproducibility and adaptation to an unseen scenario.\n\n"
        "Q1 /8: measurable question 2, two variables with units 2, two validation checks 2, causal limitation 2.\n"
        "Q2 /8: descriptive, diagnostic, predictive, prescriptive respectively; one mark classification and one mark justification each.\n"
        f"Q3 /8: population 100 and sample {sample} (2); actual 12% and sample {estimate:.2f}% (4); signed error {estimate-12:+.2f} percentage points (2).\n"
        f"Q4 /10: shortage {shortage} and surplus 0 (4); penalty R{15*shortage} (2); optimal order {demand-stock} (2); valid deterministic-model limitation (2).\n"
        f"Q5 /8: on-time {100*on_time/total:.2f}% (2); {additional} additional in fixed batch (2); +18 percentage points and +30% relative (4).\n"
        f"Q6 /8: population 65%, sample {satisfaction:.2f}% (4); selection bias (2); pseudonymised data may be reidentified (2).\n"
        "Record independent evidence and do not award marks solely from automated or learner-reported tests."
    )
    return prompts, memo

def assessment_prompts(user, revision, attempt=1):
    return assessment_content(user,revision,attempt)[0]

def passed(record):
    grade = record.grades.first() if record and record.status == "submitted" else None
    return bool(grade and grade.total >= PASS_MARK and grade.practical >= 36 and grade.defence >= 18 and grade.documentation >= 6)

@learning_access
@never_cache
@require_http_methods(["GET", "POST"])
def workspace(request, activity=None):
    if not enabled() or not is_learning_host(request):
        raise Http404
    bypass = unrestricted_learning(request.user)
    if not bypass and learning_study_path(request.user) != "DS":
        raise PermissionDenied("Data Science pathway participants only.")
    revision, data = catalogue()
    labs = {lab["id"]: lab for lab in data["labs"]}
    if activity not in {None, "practice", "assessment", *labs}:
        raise Http404
    foundation = bypass or bool((participant_foundation(request.user) or {}).get("passed"))
    scope = dict(user=request.user, version=practice_version(revision), unit="module-01")
    attempts = FoundationPracticeAttempt.objects.filter(**scope)
    best = max(attempts.values_list("correct", flat=True), default=0)
    latest = attempts.first()
    grouped = current_records(request.user, revision, [*labs,"assessment"])
    records = {key: group[-1] for key,group in grouped.items() if group}
    lab_passes = sum(passed(records.get(key)) for key in labs)
    unlocked = foundation and best >= PRACTICE_MIN
    assessment_open = unlocked and lab_passes == len(labs)
    lab = labs.get(activity)
    record = records.get(activity)
    attempt_no = len(grouped.get(activity, [])) or 1
    prompts = assessment_prompts(request.user, revision, attempt_no) if activity == "assessment" and assessment_open else []
    if request.method == "POST":
        if request.POST.get("revision") != revision:
            return HttpResponseBadRequest("Activity version changed. Reload.")
        if activity == "practice":
            answers = {}
            for q in data["questions"]:
                value = request.POST.get(q["id"], "")
                if value not in {"0", "1", "2"}:
                    return HttpResponseBadRequest("Answer all 25 questions.")
                answers[q["id"]] = option_order(request.user,revision,q["id"])[int(value)]
            correct = sum(answers[q["id"]] == q["answer"] for q in data["questions"])
            FoundationPracticeAttempt.objects.create(**scope, answers=answers, correct=correct, total=25)
            return redirect(route("practice"))
        if not (lab and unlocked or activity == "assessment" and assessment_open):
            raise PermissionDenied("Complete prerequisite activities first.")
        action = request.POST.get("action")
        answer = request.POST.get("answer", "").strip()
        reflection = request.POST.get("reflection", "").strip()
        evidence = request.POST.get("evidence_url", "").strip()
        if action == "retry":
            with transaction.atomic():
                get_user_model().objects.select_for_update().get(pk=request.user.pk)
                history = current_records(request.user,revision,[activity])[activity]
                previous = history[-1] if history else None
                if not previous or previous.status != "submitted" or not previous.grades.exists() or passed(previous):
                    return HttpResponseBadRequest("Retry requires an independently reviewed unsuccessful attempt.")
                if request.POST.get("attempt") != str(previous.pk):
                    return HttpResponseBadRequest("Attempt changed. Reload.")
                LessonSubmission.objects.create(user=request.user,lesson_key=LESSON_KEY,revision=revision,
                    activity_key=f"{activity}-{len(history)+1}",activity_title=previous.activity_title,
                    lesson_title=previous.lesson_title)
            return redirect(route(activity))
        if action not in {"draft","submit"} or len(answer) > 14000 or len(reflection) > 3500 or not valid_evidence(evidence):
            return HttpResponseBadRequest("Invalid response, length or evidence link.")
        if action == "submit" and lab and (not answer or not reflection or not evidence):
            return HttpResponseBadRequest("Provide solution, findings and GitHub evidence for laboratories; answer all assessment questions.")
        if activity == "assessment":
            if action != "submit":
                return HttpResponseBadRequest("Submit the independent assessment when finished.")
            responses = [request.POST.get(f"response{i}", "").strip() for i in range(1,7)]
            if any(not v or len(v)>1800 for v in responses):
                return HttpResponseBadRequest("Complete all six responses (maximum 1,800 characters each).")
            answer = "\n\n".join(f"{p}\nResponse: {a}" for p,a in zip(prompts,responses,strict=True))
        with transaction.atomic():
            get_user_model().objects.select_for_update().get(pk=request.user.pk)
            history = current_records(request.user,revision,[activity])[activity]
            active_key = history[-1].activity_key if history else activity
            if len(history) != len(grouped.get(activity, [])):
                return HttpResponseBadRequest("Attempt changed. Reload.")
            row, _ = LessonSubmission.objects.select_for_update().get_or_create(
                user=request.user, lesson_key=LESSON_KEY, revision=revision, activity_key=active_key,
                defaults={"lesson_title":"DS101 — Module 01", "activity_title":lab["title"] if lab else "Independent Module 01 Assessment"})
            if row.status == "submitted":
                return HttpResponseBadRequest("Submitted evidence is locked for independent review.")
            if not row.python_exercise_id:
                exercise = PythonExercise.objects.create(lesson_key=LESSON_KEY,revision=revision,activity_key=active_key,
                    **{"language":"python" if lab else "manual", "starter":lab["starter"] if lab else "",
                    "public_tests":lab["public_tests"] if lab else [], "assessor_tests":lab["assessor_tests"] if lab else [],
                    "rubric":lab["rubric"] if lab else assessment_content(request.user,revision,attempt_no)[1]})
                row.python_exercise = exercise
            row.answer, row.evidence_url, row.practice_report = answer, evidence, reflection
            if action == "submit":
                row.status, row.submitted_at = "submitted", timezone.now()
            row.save()
        return redirect(route(activity))
    questions = []
    if activity == "practice":
        for q in data["questions"]:
            selected = latest.answers.get(q["id"]) if latest else None
            order = option_order(request.user,revision,q["id"])
            questions.append({"id":q["id"],"lesson":q["lesson"],"prompt":q["prompt"],"options":[(i,q["options"][j]) for i,j in enumerate(order)],
                              "selected":order.index(selected) if selected in order else None,"feedback":q["explanation"] if latest else None,
                              "correct":selected == q["answer"] if latest else None})
    summary = []
    for key, item in labs.items():
        saved = records.get(key)
        summary.append({"id":key,"title":item["title"],"url":route(key),"passed":passed(saved),
                        "status":"Verified pass" if passed(saved) else "Reviewed" if saved and saved.grades.exists() else "Awaiting review" if saved and saved.status=="submitted" else "Draft saved" if saved else "Not started"})
    grade = record.grades.first() if record else None
    response = studio_response(request,"ds101_competency.html",{
        "revision":revision,"activity":activity,"questions":questions,"best":best,"latest":latest,
        "labs":summary,"lab":lab,"record":record,"grade":grade,"foundation":foundation,
        "unlocked":unlocked,"assessment_open":assessment_open,"lab_passes":lab_passes,
        "module_passed":assessment_open and passed(records.get("assessment")),
        "prompts":prompts,"code":record.answer if record and record.answer else lab["starter"] if lab else "",
        "retry_allowed": bool(record and record.status == "submitted" and grade and not passed(record)),
        "history": grouped.get(activity, []),
        "cases":lab["public_tests"] if lab else [],"studio_id":"ds101-lab-studio",
        "studio_cases_id":"ds101-lab-cases","python_target":"ds101-code","plot_enabled":True,
        "pass_mark":PASS_MARK,
    })
    response["X-Robots-Tag"] = "noindex, nofollow"
    response["Content-Security-Policy"] = response["Content-Security-Policy"].replace("img-src 'self';","img-src 'self' blob:;")
    return response
