"""Optional formative learning, separate from official progress and marks."""
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import redirect
from django.core.paginator import Paginator
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from users.access import learning_access, administrator_required
from .foundation_v3 import snapshot, units
from .foundation_views import scoped
from .foundation_teaching import companion_videos
from .mastery import VERSION, bank, supplement, public_question, select_question, apply_response, due, decode_choice, decode_order
from .models import MasteryStudyRecord, MasteryContentReview, MasteryStudyAttempt
from .python_views import studio_response

LEVELS = ("all", "beginner", "intermediate", "advanced")


def study_url(key):
    return reverse("learning:mastery_study", args=[key])


def get_lab(rows, key):
    unit = next((row for row in rows if row["key"] == key and row["kind"] == "lab"), None)
    if not unit:
        raise Http404
    return unit


@learning_access
@never_cache
@require_http_methods(["GET", "POST"])
def study(request, key):
    from .mastery import schema_ready
    scoped(request)
    if not schema_ready():
        return studio_response(request,"mastery_schema_pending.html",{},status=503)
    rows = snapshot(request.user)
    unit = get_lab(rows, key)
    if not unit["unlocked"]:
        raise PermissionDenied("Complete preceding foundation activities first.")
    status = MasteryContentReview.objects.filter(version=VERSION,unit=key,approved=True).first()
    if not status:
        return studio_response(request,"mastery_pending.html",{"unit":unit},status=403)
    questions = bank(unit)
    by_id = {q["id"]: q for q in questions}
    scope = dict(user=request.user, version=VERSION, unit=key)
    if request.method == "POST":
        if request.POST.get("version") != VERSION:
            return HttpResponseBadRequest("Study content changed. Reload the page.")
        action = request.POST.get("action")
        question = by_id.get(request.POST.get("question"))
        level = request.POST.get("level", "all")
        if level not in LEVELS:
            return HttpResponseBadRequest("Unknown difficulty.")
        if action in {"answer", "position"} and not question:
            return HttpResponseBadRequest("Unknown study question.")
        answer = request.POST.get("answer", "")
        if action == "answer" and question["kind"] == "choice":
            answer = decode_choice(question, answer)
            if answer is None:
                return HttpResponseBadRequest("Unknown answer option.")
        if action == "answer" and question["kind"] == "order":
            answer = decode_order(question, answer, request.POST.get("layout",""), request.user.pk,key)
            if answer is None:
                return HttpResponseBadRequest("Invalid or expired line arrangement. Reload the question.")
        challenge_code = request.POST.get("challenge_code", "")
        reflection = request.POST.get("reflection", "")
        feedback = request.POST.get("feedback", "")
        if action == "answer" and (not answer.strip() or len(answer) > 1500):
            return HttpResponseBadRequest("Enter an answer (maximum 1,500 characters).")
        if action == "code" and len(challenge_code)>16000:
            return HttpResponseBadRequest("Code is too long.")
        if action == "notes" and (len(reflection) > 2000 or len(feedback) > 1000):
            return HttpResponseBadRequest("Notes or feedback are too long.")
        if action not in {"answer", "position", "notes", "code"}:
            return HttpResponseBadRequest("Unknown study action.")
        with transaction.atomic():
            get_user_model().objects.select_for_update().get(pk=request.user.pk)
            if not MasteryContentReview.objects.select_for_update().filter(version=VERSION,unit=key,approved=True).exists():
                raise PermissionDenied("Supplement awaiting instructor review.")
            record, _ = MasteryStudyRecord.objects.get_or_create(**scope)
            if action == "answer":
                correct = apply_response(record, question, answer)
                event = record.responses[question["id"]]
                MasteryStudyAttempt.objects.create(record=record,question=question["id"],concept=question["concept"],
                    prompt=question["prompt"],expected=question.get("code_after",question["answer"]),
                    answer=event["display_answer"],
                    explanation=question["explanation"],correct=correct,delayed=event["delayed"],
                    next_due=parse_datetime(event["due"]))
            elif action == "position":
                record.last_question = question["id"]
            elif action == "code":
                record.challenge_code = challenge_code
            else:
                record.reflection, record.feedback = reflection, feedback
            record.save()
        if action == "answer":
            return redirect(study_url(key) + "?review=" + question["id"] + "&level=" + level)
        return redirect(study_url(key) + "?level=" + level)

    records = {record.unit: record for record in MasteryStudyRecord.objects.filter(user=request.user,version=VERSION)}
    record = records.get(key)
    level = request.GET.get("level", "all")
    if level not in LEVELS:
        level = "all"
    requested = request.GET.get("q", "")
    if not requested and record and record.last_question:
        requested = record.last_question
    selected = select_question(questions, record, level, requested)
    review_id = request.GET.get("review", "")
    review_question = by_id.get(review_id)
    response = record.responses.get(review_id) if record else None
    review = dict(question=review_question, response=response) if review_question and response else None
    responses = record.responses if record else {}
    now = timezone.now().isoformat()
    topics = []
    for row in rows:
        if row["kind"] != "lab" or not row["unlocked"]:
            continue
        prior = records.get(row["key"])
        if prior and prior.responses and due(prior):
            topics.append({"key":row["key"],"title":row["title"],"url":study_url(row["key"])})
    approved_keys = set(MasteryContentReview.objects.filter(version=VERSION,approved=True).values_list("unit",flat=True))
    topics = [topic for topic in topics if topic["key"] in approved_keys]
    concepts = {}
    for q in questions:
        row = concepts.setdefault(q["concept"], {"name":q["concept"],"total":0,"attempted":0,"correct":0,"due":0,"next":q["id"]})
        row["total"] += 1
        result = responses.get(q["id"])
        if result:
            row["attempted"] += 1
            row["correct"] += int(bool(result.get("correct")))
            row["due"] += int(result.get("due","")<=now)
            if not result.get("correct") or result.get("due","")<=now:
                row["next"] = q["id"]
    concepts = sorted(concepts.values(),key=lambda row:(-(row["attempted"]-row["correct"]),-row["due"],row["name"]))
    history = MasteryStudyAttempt.objects.filter(record__user=request.user,record__unit=key).select_related("record")[:50]
    context = {
        "unit":unit, "note":supplement(unit), "version":VERSION, "record":record,
        "question":public_question(selected,user_id=request.user.pk,unit=key), "level":level, "levels":LEVELS,
        "question_links":[{"id":q["id"],"level":q["level"],"kind":q["kind"],
                           "attempted":q["id"] in responses,
                           "correct":responses.get(q["id"],{}).get("correct",False)}
                          for q in questions],
        "review":review, "total":len(questions), "cases":[],
        "studio_id":"mastery-studio","studio_cases_id":"mastery-cases","python_target":"mastery-code", "attempted":len(responses),
        "correct":sum(bool(item.get("correct")) for item in responses.values()),
        "due_count":sum(item.get("due","") <= now for item in responses.values()),
        "revision_topics":topics, "content_review":status, "concepts":concepts, "attempt_history":history,
        "gaps":[{"id":q["id"],"prompt":q["prompt"],"hint":q["hint"]} for q in questions
                if q["id"] in responses and not responses[q["id"]].get("correct")],
    }
    from .curriculum_v5 import mastery_transfer_preview
    context["v5_transfer"] = mastery_transfer_preview(key)
    return studio_response(request,"mastery_study.html",context)


@administrator_required
@never_cache
@require_http_methods(["GET", "POST"])
def review_content(request):
    from .mastery import schema_ready
    if not schema_ready():
        return studio_response(request,"mastery_schema_pending.html",{},status=503)
    labs = [unit for unit in units() if unit["kind"] == "lab"]
    keys = {unit["key"] for unit in labs}
    if request.method == "POST":
        key = request.POST.get("unit")
        notes = request.POST.get("notes", "").strip()
        approved = request.POST.get("approved") == "yes"
        if request.POST.get("version") != VERSION or key not in keys or len(notes)>2000 or (approved and not notes):
            return HttpResponseBadRequest("Select valid content and document the review.")
        unit = get_lab(labs, key)
        ids = request.POST.getlist("video_id")
        starts = request.POST.getlist("video_start")
        ends = request.POST.getlist("video_end")
        if len(ids)!=len(starts) or len(ids)!=len(ends) or len(ids)>12:
            return HttpResponseBadRequest("Invalid video segment list.")
        segments = {}
        allowed = {v["id"] for v in companion_videos(unit)}
        for video_id,start,end in zip(ids,starts,ends):
            if not (video_id or start or end):
                continue
            if not approved or video_id not in allowed:
                return HttpResponseBadRequest("Approve content and select curated videos first.")
            try:
                start,end = int(start),int(end)
            except ValueError:
                return HttpResponseBadRequest("Enter start and end in seconds.")
            if not 0<=start<end<=86400:
                return HttpResponseBadRequest("Invalid segment boundaries.")
            ranges=segments.setdefault(video_id,[])
            if any(start<item["end"] and end>item["start"] for item in ranges):
                return HttpResponseBadRequest("Video segments must not overlap.")
            ranges.append({"start":start,"end":end})
        for ranges in segments.values():
            ranges.sort(key=lambda item:item["start"])
        MasteryContentReview.objects.update_or_create(version=VERSION,unit=key,
            defaults={"approved":approved,"notes":notes,"reviewed_by":request.user,"video_segments":segments})
        return redirect(reverse("learning:mastery_review"))
    statuses = {r.unit:r for r in MasteryContentReview.objects.filter(version=VERSION)}
    rows = []
    for unit in labs:
        status = statuses.get(unit["key"])
        segments = status.video_segments if status else {}
        segment_rows = [{"video_id":video_id,**segment} for video_id,ranges in segments.items()
                        for segment in (ranges if isinstance(ranges,list) else [ranges])]
        segment_rows += [{} for _ in range(max(0,12-len(segment_rows)))]
        rows.append({"unit":unit,"note":supplement(unit),"questions":bank(unit),"status":status,
                     "videos":companion_videos(unit),"segments":segment_rows})
    selected = request.GET.get("unit","")
    feedback = list(MasteryStudyRecord.objects.filter(version=VERSION,unit=selected).exclude(feedback="")
                    .order_by("-updated_at").values_list("feedback",flat=True)[:20]) if selected in keys else []
    return studio_response(request,"mastery_review.html",{"rows":rows,"version":VERSION,
                            "feedback":feedback,"selected":selected})


@learning_access
@never_cache
@require_http_methods(["GET"])
def history(request,key):
    from .mastery import schema_ready
    scoped(request)
    if not schema_ready():
        return studio_response(request,"mastery_schema_pending.html",{},status=503)
    unit=get_lab(units(),key)
    records=MasteryStudyRecord.objects.filter(user=request.user,unit=key).order_by("-updated_at")
    attempts=MasteryStudyAttempt.objects.filter(record__user=request.user,record__unit=key).select_related("record").order_by("-id")
    selected=request.GET.get("version","")
    if selected:
        if not records.filter(version=selected).exists():
            raise Http404
        attempts=attempts.filter(record__version=selected)
    page=Paginator(attempts,25).get_page(request.GET.get("page"))
    return studio_response(request,"mastery_history.html",{"unit":unit,"records":records,"page":page,
        "selected":selected,"current_version":VERSION})
