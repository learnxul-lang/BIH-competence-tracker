import os
from pathlib import Path
from datetime import timedelta
from django.utils import timezone
from django.views.decorators.http import require_GET
from django.http import HttpResponse
from .revision import review_states
from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import render, redirect
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from users.access import approved_participant, learning_study_path
from learning.public_learning import catalogue, enabled
from learning.python_views import studio_response
from .models import PracticePack, PracticeAttempt, LabDraft
from .analytics import practice_completed


def pack_for(request):
    if not enabled():
        raise Http404
    if learning_study_path(request.user) not in {"DS","DE"}:
        raise PermissionDenied("Data pathway participants only.")
    revision=getattr(settings,"BIH_V4_PRACTICE_REVISION",os.environ.get("BIH_V4_PRACTICE_REVISION",""))
    pack=PracticePack.objects.filter(revision=revision,approved=True).first()
    if pack and pack.content.get("teaching_blob") != catalogue()["blob_sha"]:
        return None
    return pack


@approved_participant
@never_cache
@require_http_methods(["GET","POST"])
def practice(request):
    pack=pack_for(request)
    if pack is None:
        return studio_response(request,"v4learning/practice.html",{"pending":True},status=503)
    questions=pack.content["questions"]
    labs=pack.content["laboratories"]
    lessons={r["id"]:r for r in catalogue()["lessons"]}
    question_map={q["id"]:q for q in questions}
    lab_map={q["id"]:q for q in labs}
    selected=request.GET.get("q","")
    labid=request.GET.get("lab","")
    filter_id=request.GET.get("lesson","")
    if filter_id and filter_id not in lessons:
        raise Http404
    if request.method=="POST":
        if request.POST.get("revision")!=pack.revision:
            return HttpResponseBadRequest("Practice revision changed. Reload.")
        action=request.POST.get("action")
        key=request.POST.get("id","")
        if action=="answer" and key in question_map:
            q=question_map[key]
            answer=request.POST.get("answer","").strip()
            if not answer or len(answer)>2000:
                return HttpResponseBadRequest("Enter an answer of at most 2,000 characters.")
            outcome="reviewed" if q["kind"]=="self-review" else (
                "correct" if answer==q["answer"] else "incorrect")
            if PracticeAttempt.objects.filter(pack=pack,user=request.user,created_at__gt=timezone.now()-timedelta(minutes=1)).count()>=40:
                return HttpResponse("Practice rate limit reached.",status=429)
            PracticeAttempt.objects.create(pack=pack,user=request.user,question=key,answer=answer,outcome=outcome)
            practice_completed(request.user)
            return redirect(request.path+"?q="+key+"&review=1")
        if action in {"save","complete"} and key in lab_map:
            code=request.POST.get("code","")
            if len(code)>16000 or (action=="complete" and not code.strip()):
                return HttpResponseBadRequest("Invalid code length or empty completion.")
            with transaction.atomic():
                LabDraft.objects.update_or_create(pack=pack,user=request.user,laboratory=key,
                    defaults={"code":code,"completed":action=="complete"})
            if action=="complete":
                practice_completed(request.user)
            return redirect(request.path+"?lab="+key)
        return HttpResponseBadRequest("Unknown formative activity.")
    if selected and selected not in question_map or labid and labid not in lab_map:
        raise Http404
    q=question_map.get(selected)
    lab=lab_map.get(labid)
    attempt=PracticeAttempt.objects.filter(pack=pack,user=request.user,question=selected).order_by("-id").first() if q and request.GET.get("review")=="1" else None
    draft=LabDraft.objects.filter(pack=pack,user=request.user,laboratory=labid).first() if lab else None
    states=review_states(PracticeAttempt.objects.filter(pack=pack,user=request.user).order_by("created_at","id").values("question","outcome","created_at").iterator())
    latest={key:state["outcome"] for key,state in states.items()}
    now=timezone.now()
    counts={}
    for question in questions:
        item=counts.setdefault(question["lesson"],{"total":0,"attempted":0,"correct":0,"reviewed":0,"due":0,"next":""})
        item["total"]+=1
        status=latest.get(question["id"])
        if status:
            item["attempted"]+=1
            item["correct"]+=status=="correct"
            item["reviewed"]+=status=="reviewed"
        due=bool(status and states[question["id"]]["due"]<=now)
        item["due"]+=due
        if not item["next"] and (status is None or status=="incorrect" or due):
            item["next"]=question["id"]
    profile=[{"id":k,"title":lessons[k]["title"],**v} for k,v in counts.items()]
    allowed_questions=[{"id":x["id"],"prompt":x["prompt"],"lesson":lessons[x["lesson"]]["title"],"outcome":latest.get(x["id"],"")} for x in questions if not filter_id or x["lesson"]==filter_id]
    public_q={k:v for k,v in q.items() if k not in {"answer","explanation"}} if q else None
    return studio_response(request,"v4learning/practice.html",{
        "pack":pack.revision,"question":public_q,"lab":lab,"draft":draft,"attempt":attempt,
        "explanation":q["explanation"] if attempt else None,
        "expected":q.get("answer") if attempt else None,
        "questions":allowed_questions,"labs":[x for x in labs if not filter_id or x["lesson"]==filter_id],
        "profile":profile,"lessons":list(lessons.values()),"filter_id":filter_id,
        "cases":lab["tests"] if lab else [],"studio_id":"v4-studio","studio_cases_id":"v4-cases",
        "python_target":"v4-code","trace_enabled":False})


DATASET=Path(__file__).with_name("data")/"retail.csv"


@approved_participant
@never_cache
@require_GET
def dataset_workspace(request):
    if pack_for(request) is None:
        raise Http404
    csv=DATASET.read_text(encoding="utf-8")
    starter=("import io\\nimport numpy as np\\nimport pandas as pd\\nimport matplotlib\\nmatplotlib.use('Agg')\\nimport matplotlib.pyplot as plt\\n"
             +"csv = "+repr(csv)+"\\n"
             +"df = pd.read_csv(io.StringIO(csv))\\n"
             +"df['revenue'] = df['quantity'] * df['unit_price']\\n"
             +"totals = df.groupby('product')['revenue'].sum()\\n"
             +"print(totals.to_dict())\\nprint('Mean quantity:', np.mean(df['quantity']))\\n"
             +"totals.plot(kind='bar', title='Revenue by product', ylabel='Revenue (R)')\\n").replace("\\\\n","\\n")
    response=studio_response(request,"v4learning/dataset.html",{"starter":starter,"cases":[],
        "studio_id":"v4-dataset-studio","studio_cases_id":"v4-dataset-cases",
        "python_target":"v4-dataset-code","plot_enabled":True})
    response["Content-Security-Policy"]=response["Content-Security-Policy"].replace("img-src 'self';","img-src 'self' blob:;")
    return response


@approved_participant
@never_cache
@require_GET
def dataset_csv(request):
    if pack_for(request) is None:
        raise Http404
    response=HttpResponse(DATASET.read_bytes(),content_type="text/csv; charset=utf-8")
    response["Content-Disposition"]='attachment; filename="synthetic-retail.csv"'
    return response
