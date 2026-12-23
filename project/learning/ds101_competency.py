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
from .public_learning import enabled, flag
from .python_assessment import validate_cases, validate_sql_cases
from .python_views import studio_response
from .ds101_mastery import evidence_for, fresh_cases, mastery_questions, mark_number

LESSON_KEY = "ds101-module-01"
VERSION = "ds101-m01-v1.1"
PASS_MARK = 75
PRACTICE_MIN = 20

@lru_cache(maxsize=6)
def catalogue(module=1):
    if module not in (1,2,3,4,5,6):
        raise Http404
    raw = Path(__file__).with_name("ds101_competency.json" if module == 1 else f"ds101_module{module:02}_competency.json").read_bytes()
    data = json.loads(raw)
    revision = hashlib.sha1(raw, usedforsecurity=False).hexdigest()
    assert len(data["questions"]) == {1:25,2:30,3:30,4:35,5:35,6:35}[module]
    assert len(data["labs"]) == {1:4,2:6,3:5,4:7,5:7,6:7}[module]
    for lab in data["labs"]:
        for key in ("public_tests", "assessor_tests"):
            validator = validate_sql_cases if lab.get("language") == "sql" else validate_cases
            validator(json.dumps(lab[key]))
    return revision, data

def route(activity=None, module=1):
    prefix = "public_learning:ds101_" if module == 1 else f"public_learning:ds101_m{module:02}_"
    return reverse(prefix+"activity", args=[activity]) if activity else reverse(prefix+"competency")

def practice_version(revision, module=1):
    return (VERSION if module == 1 else f"ds101-m{module:02}-v1.0") + "-" + revision[:16]

def option_order(user, revision, question):
    return sorted(range(3), key=lambda i: salted_hmac("ds101-practice-order", f"{user.pk}:{revision}:{question}:{i}").hexdigest())

def current_records(user, revision, activities, lesson_key=LESSON_KEY):
    grouped = {key: [] for key in activities}
    for row in LessonSubmission.objects.filter(user=user, lesson_key=lesson_key, revision=revision).prefetch_related("grades").order_by("id"):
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


def module2_assessment(user, revision, attempt=1):
    n = int(salted_hmac("ds101-m02-assessment", f"{user.pk}:{revision}:{attempt}").hexdigest()[:8],16)
    a = 2+n%5
    b = 3+n%4
    cutoff = 1+n%2
    prompts = [
        "1 (8 marks): Design a customer/order schema with primary and foreign keys. Specify target grain and how to retain customers without orders.",
        f"2 (8 marks): A project has {a} attendance rows and {b} review rows. What join count results when joined on project id alone? Write a strategy to avoid multiplicative aggregation and explain COUNT(*) vs COUNT(child_id).",
        "3 (8 marks): Write a CTE returning client_id and paid known revenue >= 100, ordered by client_id. Explain WHERE versus HAVING and the handling of NULL.",
        "4 (10 marks): Write a query producing id, day and running sum of known order amounts, ordered by day,id. Explain ROWS framing, ties, and how LAG differs from an aggregate.",
        "5 (8 marks): Write a query reporting total, known and missing order amounts; explain why duplicate client/day rows and missing amounts require investigation rather than deletion or zero imputation.",
        f"6 (8 marks): Write Python sqlite3/pandas code extracting known amount totals for day <= {cutoff} with a bound parameter; specify grain, cutoff, and two validation checks. Explain leakage risk.",
    ]
    memo = (
        "Written /50 scaled to practical /60; independent defence /30; documentation and modification /10. "
        "Q1 /8: schema keys 4, grain 2, left join 2. "
        f"Q2 /8: {a*b} rows (2), preaggregate each child (4), COUNT distinction (2). "
        "Q3 /8: correct CTE and threshold (4), row vs group filter (2), missing amounts (2). "
        "Q4 /10: correct window query (4), ROWS frame and tie breaker (4), LAG (2). "
        "Q5 /8: correct three counts (4), duplicate semantics (2), missing policy (2). "
        f"Q6 /8: bound cutoff {cutoff} and grouped extraction (4), grain and validation (2), leakage (2). "
        "Accept equivalent correct SQLite; independently verify on novel data and record evidence."
    )
    return prompts,memo

def module_verified(user,module):
    revision,data = catalogue(module)
    activities = [lab["id"] for lab in data["labs"]] + ["assessment"]
    grouped = current_records(user,revision,activities,f"ds101-module-{module:02}")
    total = len(data["questions"])
    practice_pass = FoundationPracticeAttempt.objects.filter(user=user,version=practice_version(revision,module),unit=f"module-{module:02}",correct__gte=total*80//100,total=total).exists()
    return practice_pass and all(grouped[key] and passed(grouped[key][-1]) for key in activities)


def module3_assessment(user, revision, attempt=1):
    n = int(salted_hmac("ds101-m03-assessment", f"{user.pk}:{revision}:{attempt}").hexdigest()[:8],16)
    size = 2**(3+n%5)
    pairs = 5+n%9
    target = 4+n%3
    values = [1,3,3,target,target,9,12]
    prompts = [
        "1 (8 marks): Choose structures for raw observations, category counts, unique membership and a fixed coordinate. Justify each choice, including duplicate handling.",
        "2 (8 marks): Starting with queue A,B, add C, remove twice, add D. Give removed and remaining records. Compare with stack order, explain deque versus list.pop(0), and define an empty policy.",
        f"3 (8 marks): For sorted values {values}, design binary boundary search for the first value >= {target}. Trace midpoint decisions, report index, and explain preconditions and duplicates.",
        "4 (10 marks): Implement a stable ascending-score insertion sort for records [id,score], preserving the original input. Explain ties, worst-case time and auxiliary space.",
        f"5 (8 marks): For n={pairs}, count full nested-loop iterations and unordered distinct pairs. For n={size}, give worst-case linear and binary-search comparisons. Explain why Big O is not elapsed time.",
        "6 (8 marks): Design a fair benchmark comparing repeated list membership with a set. Include correctness, input sizes, repetitions, construction time, memory and an interpretation limitation.",
    ]
    memo = (
        "Written /50 scaled to practical /60; defence /30; documentation and live modification /10. "
        "Q1 /8: list, dictionary, set, tuple with suitable reasons (2 each). "
        "Q2 /8: queue removes A,B and leaves C,D (3); stack removes C,B and leaves A,D bottom to top (2); deque avoids shifting (2); empty policy (1). "
        "Q3 /8: first qualifying index 3 (2); valid boundary algorithm and trace (4); sorted precondition and duplicate semantics (2). "
        "Q4 /10: correct insertion sort (4), strict comparison and stable ties (2), copy original (2), O(n²) worst time and O(n) copy space (2). "
        f"Q5 /8: {pairs*pairs} and {pairs*(pairs-1)//2} (2 each), {size} and {size.bit_length()} comparisons (1 each), growth versus elapsed time (2). "
        "Q6 /8: matched workloads and correctness (2), sizes and repeated median (2), construction and memory (2), interpretation limits (2). Independently verify with unseen cases."
    )
    return prompts,memo

# Compatibility for callers of the original Module 01 helper.
def module1_verified(user):
    return module_verified(user,1)


def module4_assessment(user,revision,attempt=1):
    n=int(salted_hmac("ds101-m04-assessment",f"{user.pk}:{revision}:{attempt}").hexdigest()[:8],16)
    price=200+25*(n%9)
    wood=90+5*(n%9)
    slots=70
    start=10*(n%11)
    prompts=[
        "1 (8 marks): In your retail project, define customer/product feature vectors, explain scale and zero vectors, calculate the cosine similarity of [3,4] and [4,3], and justify a recommendation.",
        f"2 (8 marks): Store A sells [12,8,5] and store B [6,10,4]; prices [150,{price},450] in rand. Calculate both revenues with matrix multiplication, give dimensions and explain the difference from profit.",
        f"3 (8 marks): Rotate point (2,3) counterclockwise by 90 degrees, give the matrix and determinant. Solve the factory equations 2x+y={wood}, x+y={slots}; explain feasibility and rank.",
        "4 (8 marks): Fit the sales observations (1,2),(2,3),(3,5) by least squares. Explain intercept column, projection, SSE and a held-out evaluation for your project.",
        f"5 (8 marks): With A=[[0.8,0.3],[0.2,0.7]], begin with [{start},{100-start}] customers. Calculate one transition, identify eigenvalues and stationary counts. Explain model limitations.",
        "6 (10 marks): For centred data [[-2,-1],[-1,-2],[1,2],[2,1]], calculate the covariance, explained variance of PC1 and one reconstructed observation. Explain training-only fitting and SVD image approximation limitations.",
    ]
    memo=(
        "Written /50 scaled to practical /60. The integrated retail evidence repository is mandatory; verify reproducibility and consistency with the written reasoning. Defence /30: run the project, verify independent synthetic data, review recommendations, revenue, residuals/held-out error, retention and PCA, question limitations. Documentation/live modification /10: reproduce results and adapt a novel input. "
        "Q1 /8: vectors/meaning (2), scaling and zero policy (2), cosine 24/25=.96 (2), justification (2). "
        f"Q2 /8: R{12*150+8*price+5*450} and R{6*150+10*price+4*450} (4), shapes (2), revenue not profit (2). "
        f"Q3 /8: [[0,-1],[1,0]], (-3,2), det 1 (4); x={wood-slots}, y={2*slots-wood}, nonnegative/rank 2 (4). "
        "Q4 /8: intercept 1/3 and slope 1.5 (2), ones and projection (2), SSE 1/6 (2), held-out design (2). "
        f"Q5 /8: [{30+.5*start:g},{70-.5*start:g}] (2), eigenvalues 1,0.5 (2), [60,40] (2), assumptions (2). "
        "Q6 /10: covariance [[10/3,8/3],[8/3,10/3]] (3), 90% (2), first reconstruction [-1.5,-1.5] or other correct row (2), leakage and SVD limitations (3)."
    )
    return prompts,memo


def module5_assessment(user,revision,attempt=1):
    n=int(salted_hmac("ds101-m05-assessment",f"{user.pk}:{revision}:{attempt}").hexdigest()[:8],16)
    price=30+5*(n%9)
    q=50+10*(n%11)
    w=1+n%5
    start=5+n%5
    cap=40+5*(n%5)
    duration=2+n%3
    prompts=[
        f"1 (8 marks): Demand is 200-2p for 0<=p<=100. At price R{price}, calculate demand and revenue; specify domain, explain continuity and a free-delivery fee discontinuity.",
        f"2 (8 marks): For C(q)=500+10q+.05q^2, calculate C({q}), marginal cost, exact next-unit cost and interpret the second derivative. State units and assumptions.",
        f"3 (8 marks): For delivery cost 20+3d+2w+.1dw at d=10,w={w}, calculate both partials. Derive the gradient of (2v-4)^2 at v=1 and explain the chain rule and finite-difference verification.",
        f"4 (10 marks): Compare MAE and MSE for errors [1,1,10]. Starting at weight {start}, take one gradient-descent step for (weight-3)^2 with eta=.25; give new loss and explain divergence, held-out evaluation and simultaneous parameter updates.",
        f"5 (8 marks): Maximise (p-30)(200-2p)-500 over 0<=p<={cap}. Explain derivative, boundaries, feasibility, then formulate the factory constraints for 80 wood/60 slots and give the best integer plan.",
        f"6 (8 marks): Integrate P(t)=2+t from 0 to {duration} hours; approximate energy for times [0,2,4] and powers [2,3,6] using trapezoids. Explain units, irregular sampling and how your project validates results.",
    ]
    next_w=start-.25*2*(start-3)
    memo=(
        "Written /50 scaled to practical /60; independent defence /30; documentation and live modification /10. Integrated synthetic retail operations evidence is mandatory: independently verify code, inputs, derivative checks, training/held-out metrics, feasible optimisation, energy units and reproducibility. "
        f"Q1 /8: demand {200-2*price}, revenue {price*(200-2*price)} (4); valid domain and continuity (2); fee jump (2). "
        f"Q2 /8: cost {500+10*q+.05*q*q:g}, derivative {10+.1*q:g}, next cost {10+.1*q+.05:g} (6); units and positive curvature (2). "
        f"Q3 /8: partials {3+.1*w:g},3 (2); chain-rule gradient -8 (4); centred finite difference (2). "
        f"Q4 /10: MAE 4/MSE 34 (3); next weight {next_w:g}, loss {(next_w-3)**2:g} (3); divergence and held-out checks (2); simultaneous update (2). "
        f"Q5 /8: derivative 260-4p and concavity (2); optimum {cap}, profit {(cap-30)*(200-2*cap)-500} (2); constraints (2); tables20 chairs40 contribution2200 (2). "
        f"Q6 /8: antiderivative and {2*duration+.5*duration**2:g} kWh (3); trapezoid 14 kWh (3); widths and validation (2)."
    )
    return prompts,memo


def module6_assessment(user,revision,attempt=1):
    from math import comb, exp, sqrt
    n=int(salted_hmac("ds101-m06-assessment",f"{user.pk}:{revision}:{attempt}").hexdigest()[:8],16)
    overlap=10+5*(n%5)
    prior=(1+n%5)/100
    defect=(1+n%4)/10
    sample=10+10*(n%5)
    review=20+10*(n%5)
    posterior=.9*prior/(.9*prior+.05*(1-prior))
    prompts=[
        f"1 (8 marks): Of 100 shoppers, 40 bought shirts, 35 hoodies, {overlap} both. Calculate either, both and neither; explain independence and give one source of dependent deliveries.",
        f"2 (8 marks): Fraud prior {prior:.2f}, sensitivity .9 and false-positive rate .05. Draw a probability tree, compute posterior given alert, interpret precision and explain why a flagged transaction needs review.",
        f"3 (8 marks): For ten independent components with defect probability {defect:.1f}, calculate exactly two defects and expected defects; for Poisson rate 4 compute zero arrivals. Explain assumptions and a violation.",
        "4 (8 marks): Component diameters are normal with mean 50 mm and std .2 mm. Compute z for 50.4 mm and acceptance in [49.6,50.4]; find probability of an exponential interarrival within 10 min at .1/min. Interpret density and units.",
        f"5 (10 marks): Demand 20,40,60 has probabilities .2,.5,.3; price R50, cost R30, clearance R10. Compare expected profit for purchasing 20,40,60. Compare supplier A delivery 2/4 and B 1/5 equally likely. Calculate SE for conversion p=.3, n={sample}; explain how Monte Carlo validates stockout risk and why more trials cannot cure bias.",
        f"6 (8 marks): Given TP40 FP50 TN900 FN10 and review R{review}, missed event R500, compute precision, recall, accuracy and cost. Explain threshold selection, calibration and separate test evaluation in your integrated project.",
    ]
    memo=(
        "Written /50 scaled to practical /60. Independently verify mandatory synthetic Business Risk Analytics project, reproducible data/code, assumptions, uncertainty, exact-versus-simulated checks and validation/test separation. Defence /30: ask novel scenarios and verify actual implementation. Documentation/live modification /10. "
        f"Q1 /8: either {(75-overlap)/100:.2f}, both {overlap/100:.2f}, neither {(25+overlap)/100:.2f} (4); independence test and common cause (4). "
        f"Q2 /8: tree (3), posterior {posterior:.6f} (3), precision/review interpretation (2). "
        f"Q3 /8: binomial {comb(10,2)*defect**2*(1-defect)**8:.6f} (2), mean {10*defect:g} (2), Poisson {exp(-4):.6f} (2), assumptions (2). "
        "Q4 /8: z=2 (2), normal .9545 (2), exponential .632121 (2), density and units (2). "
        f"Q5 /10: profits R400/640/480 and choose 40 (3); means3, variances1/4 (3); SE {sqrt(.21/sample):.6f} (2); simulation and bias (2). "
        f"Q6 /8: precision 40/90, recall .8, accuracy .94, cost R{90*review+5000} (4); threshold/calibration/test separation (4)."
    )
    return prompts,memo

@learning_access
@never_cache
@require_http_methods(["GET", "POST"])
def workspace(request, activity=None, module=1):
    if not enabled() or not is_learning_host(request):
        raise Http404
    bypass = unrestricted_learning(request.user)
    if not bypass and learning_study_path(request.user) != "DS":
        raise PermissionDenied("Data Science pathway participants only.")
    revision, data = catalogue(module)
    lesson_key = f"ds101-module-{module:02}"
    module_label = f"Module {module:02}"
    total_questions = len(data["questions"])
    practice_min = total_questions * 80 // 100
    destination = lambda key=None: route(key,module)
    assessment_fn = {1:assessment_content,2:module2_assessment,3:module3_assessment,4:module4_assessment,5:module5_assessment,6:module6_assessment}[module]
    labs = {lab["id"]: lab for lab in data["labs"]}
    if activity not in {None, "practice", "mastery", "assessment", *labs}:
        raise Http404
    if activity == "mastery":
        try:
            variant = int(request.POST.get("variant", request.GET.get("variant", "0")))
        except (ValueError, TypeError):
            return HttpResponseBadRequest("Invalid practice variant.")
        if not 0 <= variant <= 99:
            return HttpResponseBadRequest("Invalid practice variant.")
        questions = mastery_questions(request.user,revision,module,variant)
        results = []
        if request.method == "POST":
            if request.POST.get("revision") != revision:
                return HttpResponseBadRequest("Activity version changed. Reload.")
            for i,q in enumerate(questions):
                raw = request.POST.get(f"number{i}", "")[:80]
                results.append({**q, "given":raw,"correct":mark_number(raw,q["expected"])})
        from django.shortcuts import render
        response = render(request,"ds101_mastery.html",{"module_label":module_label,"revision":revision,"variant":variant,"next_variant":(variant+1)%100,"questions":[q["prompt"] for q in questions],"results":results,"workspace_url":destination(),"mastery_url":destination("mastery")})
        response["X-Robots-Tag"]="noindex, nofollow"
        return response
    foundation = bypass or bool((participant_foundation(request.user) or {}).get("passed"))
    previous_verified = bypass or all(module_verified(request.user,m) for m in range(1,module))
    scope = dict(user=request.user, version=practice_version(revision,module), unit=f"module-{module:02}")
    attempts = FoundationPracticeAttempt.objects.filter(**scope)
    best = max(attempts.values_list("correct", flat=True), default=0)
    latest = attempts.first()
    grouped = current_records(request.user, revision, [*labs,"assessment"],lesson_key)
    records = {key: group[-1] for key,group in grouped.items() if group}
    lab_passes = sum(passed(records.get(key)) for key in labs)
    unlocked = foundation and previous_verified and best >= practice_min
    assessment_open = unlocked and lab_passes == len(labs)
    lab = labs.get(activity)
    record = records.get(activity)
    attempt_no = len(grouped.get(activity, [])) or 1
    prompts = assessment_fn(request.user, revision, attempt_no)[0] if activity == "assessment" and assessment_open else []
    if request.method == "POST":
        if request.POST.get("revision") != revision:
            return HttpResponseBadRequest("Activity version changed. Reload.")
        if activity == "practice":
            answers = {}
            for q in data["questions"]:
                value = request.POST.get(q["id"], "")
                if value not in {"0", "1", "2"}:
                    return HttpResponseBadRequest(f"Answer all {total_questions} questions.")
                answers[q["id"]] = option_order(request.user,revision,q["id"])[int(value)]
            correct = sum(answers[q["id"]] == q["answer"] for q in data["questions"])
            FoundationPracticeAttempt.objects.create(**scope, answers=answers, correct=correct, total=total_questions)
            return redirect(destination("practice"))
        if not (lab and unlocked or activity == "assessment" and assessment_open):
            raise PermissionDenied("Complete prerequisite activities first.")
        action = request.POST.get("action")
        answer = request.POST.get("answer", "").strip()
        reflection = request.POST.get("reflection", "").strip()
        evidence = request.POST.get("evidence_url", "").strip()
        if action == "retry":
            with transaction.atomic():
                get_user_model().objects.select_for_update().get(pk=request.user.pk)
                history = current_records(request.user,revision,[activity],lesson_key)[activity]
                previous = history[-1] if history else None
                if not previous or previous.status != "submitted" or not previous.grades.exists() or passed(previous):
                    return HttpResponseBadRequest("Retry requires an independently reviewed unsuccessful attempt.")
                if request.POST.get("attempt") != str(previous.pk):
                    return HttpResponseBadRequest("Attempt changed. Reload.")
                LessonSubmission.objects.create(user=request.user,lesson_key=lesson_key,revision=revision,
                    activity_key=f"{activity}-{len(history)+1}",activity_title=previous.activity_title,
                    lesson_title=previous.lesson_title)
            return redirect(destination(activity))
        if action not in {"draft","submit"} or len(answer) > 14000 or len(reflection) > 3500 or not valid_evidence(evidence):
            return HttpResponseBadRequest("Invalid response, length or evidence link.")
        if action == "submit" and lab and (not answer or not reflection or not evidence):
            return HttpResponseBadRequest("Provide solution, findings and GitHub evidence for laboratories; answer all assessment questions.")
        if activity == "assessment":
            if data.get("project") and (not evidence or not reflection):
                return HttpResponseBadRequest("Include integrated project evidence and findings.")
            if action != "submit":
                return HttpResponseBadRequest("Submit the independent assessment when finished.")
            responses = [request.POST.get(f"response{i}", "").strip() for i in range(1,7)]
            if any(not v or len(v)>1800 for v in responses):
                return HttpResponseBadRequest("Complete all six responses (maximum 1,800 characters each).")
            answer = "\n\n".join(f"{p}\nResponse: {a}" for p,a in zip(prompts,responses,strict=True))
        with transaction.atomic():
            get_user_model().objects.select_for_update().get(pk=request.user.pk)
            history = current_records(request.user,revision,[activity],lesson_key)[activity]
            active_key = history[-1].activity_key if history else activity
            if len(history) != len(grouped.get(activity, [])):
                return HttpResponseBadRequest("Attempt changed. Reload.")
            row, _ = LessonSubmission.objects.select_for_update().get_or_create(
                user=request.user, lesson_key=lesson_key, revision=revision, activity_key=active_key,
                defaults={"lesson_title":f"DS101 — {module_label}", "activity_title":lab["title"] if lab else f"Independent {module_label} Assessment"})
            if row.status == "submitted":
                return HttpResponseBadRequest("Submitted evidence is locked for independent review.")
            if not row.python_exercise_id:
                exercise = PythonExercise.objects.create(lesson_key=lesson_key,revision=revision,activity_key=active_key,
                    **{"language":lab.get("language","python") if lab else "manual", "starter":lab["starter"] if lab else "",
                    "public_tests":lab["public_tests"] if lab else [], "assessor_tests":fresh_cases(request.user,revision,module,lab,active_key) if lab else [],
                    "rubric":(lab["rubric"]+"\nV1.8 independent evidence: "+evidence_for(module,lab["id"])+"\nReviewer: verify actual repository outputs, independently execute generated inputs and record live modification; do not accept browser reports alone.") if lab else assessment_fn(request.user,revision,attempt_no)[1]})
                row.python_exercise = exercise
            row.answer, row.evidence_url, row.practice_report = answer, evidence, reflection
            if action == "submit":
                row.status, row.submitted_at = "submitted", timezone.now()
            row.save()
        return redirect(destination(activity))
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
        summary.append({"id":key,"title":item["title"],"url":destination(key),"passed":passed(saved),
                        "status":"Verified pass" if passed(saved) else "Reviewed" if saved and saved.grades.exists() else "Awaiting review" if saved and saved.status=="submitted" else "Draft saved" if saved else "Not started"})
    grade = record.grades.first() if record else None
    # Limit discovery to the final workspace. Each destination still verifies
    # the participant, all prerequisites and its own independent release flag.
    gateway_links = []
    if module == 6 and not activity and not bypass and foundation and previous_verified and assessment_open and passed(records.get("assessment")):
        for section, label in (("theory", "Theory"), ("practical", "Practical"),
                               ("project", "Industry project"), ("supervised", "Supervised assessment")):
            if flag(f"BIH_DS101_GATEWAY_{section.upper()}_ENABLED"):
                gateway_links.append((label, reverse(f"public_learning:ds101_gateway_{section}")))
    response = studio_response(request,"ds101_competency.html",{
        "gateway_links": gateway_links,
        "revision":revision,"activity":activity,"questions":questions,"best":best,"latest":latest,
        "labs":summary,"lab":lab,"record":record,"grade":grade,"foundation":foundation,
        "unlocked":unlocked,"assessment_open":assessment_open,"lab_passes":lab_passes,
        "module_passed":assessment_open and passed(records.get("assessment")),
        "prompts":prompts,"project":data.get("project"),"code":record.answer if record and record.answer else lab["starter"] if lab else "",
        "retry_allowed": bool(record and record.status == "submitted" and grade and not passed(record)),
        "history": grouped.get(activity, []),
        "cases":lab["public_tests"] if lab else [],"studio_id":"ds101-lab-studio",
        "studio_cases_id":"ds101-lab-cases","python_target":"ds101-code","plot_enabled":True,
        "pass_mark":PASS_MARK, "module":module, "module_label":module_label, "question_total":total_questions,
        "practice_min":practice_min, "lab_total":len(labs), "previous_verified":previous_verified,"previous_module_label":f"Modules 01–{module-1:02}" if module>2 else "Module 01",
        "workspace_url":destination(), "practice_url":destination("practice"), "mastery_url":destination("mastery"), "lab_evidence":evidence_for(module,lab["id"]) if lab else "", "assessment_url":destination("assessment"),
        "language":lab.get("language","python") if lab else "manual", "sqlite_required":module == 2,
    })
    response["X-Robots-Tag"] = "noindex, nofollow"
    response["Content-Security-Policy"] = response["Content-Security-Policy"].replace("img-src 'self';","img-src 'self' blob:;")
    return response
