"""CDF B/C/D protected pilot. Runtime results are advisory."""
from datetime import timedelta, timezone as utc_timezone
import json
import uuid
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.http import Http404, HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods, require_safe
from users.access import is_participant, learning_study_path
from .cdf_gateway import VERSION, eligibility, SECTIONS
from .cdf_gateway_views import learner, reviewer
from .cdf_gateway_sections import (CRITERIA,DURATIONS,MINIMUM,PROJECT_FIELDS,issue_practical,
    issue_project,issue_defence,parse_answers,parse_grade,field,sha,COMMIT)
from .models import CDFGatewaySectionAttempt as Attempt, CDFGatewaySectionGrade as Grade
from .python_views import studio_response

def now():
    return timezone.now()

def render_page(request, context):
    response=studio_response(request,"cdf_gateway_section.html",{**context,"cases":[]})
    response["Content-Security-Policy"]=response["Content-Security-Policy"].replace("img-src 'self'","img-src 'self' blob:")
    response["X-Robots-Tag"]="noindex, nofollow, noarchive"
    response["Referrer-Policy"]="same-origin"
    return response

def result(row):
    return Grade.objects.filter(attempt=row).values("total","marks","feedback").first()

def title(section):
    return next(x[1] for x in SECTIONS if x[0]==section)

def scoped_section(section):
    if section not in DURATIONS:
        raise Http404
    return section

def expire(row,current):
    if row.status=="open" and current>=row.deadline:
        row.status="expired";row.submitted_at=row.deadline
        row.save(update_fields=["status","submitted_at"])
        return True
    return False

def candidate_context(row):
    expired=row.status=="expired" or (row.status=="open" and now()>=row.deadline)
    visible=row.section!="D" or row.released_at is not None
    tasks=[]
    if visible:
        for q in row.issued.get("tasks",[]):
            key=q["key"]
            tasks.append({**q,"answer":row.answers.get(key,{"code":q["starter"],"explanation":"","evidence":""}),
                          "editor_id":key+"-editor","fixture_id":key+"-fixture","cases_id":key+"-cases","studio_id":key+"-studio"})
    context=dict(section=row.section,title=title(row.section),attempt_id=row.pk,status=row.status,
        deadline=row.deadline,scheduled_at=row.scheduled_at,revision=row.revision,
        remaining=max(0,int((row.deadline-now()).total_seconds())) if row.deadline else 0,
        expired=expired,needs_finalise=row.status=="open" and expired,
        editable=row.status=="open" and not expired and visible,tasks=tasks,
        result=result(row),waiting_release=row.section=="D" and not visible)
    if row.section=="C":
        context.update(project_prompt=row.issued["prompt"],digest=row.issued["digest"],
            project_fields=[(k,v,row.answers.get(k,row.issued["digest"] if k=="digest" else "")) for k,v in PROJECT_FIELDS.items()])
    return context

@never_cache
@csrf_protect
@require_http_methods(["GET","POST"])
def entry(request,section):
    learner(request);scoped_section(section)
    row=Attempt.objects.filter(user=request.user,version=VERSION,section=section).first()
    if row:
        return redirect("learning:cdf_section_attempt",attempt_id=row.pk)
    if request.method=="GET":
        return render_page(request,dict(entry=True,section=section,title=title(section),duration=DURATIONS[section]))
    if section=="D" or request.POST.getlist("action")!=["start"]:
        return HttpResponseBadRequest("Explicit start required; D is started by an assigned supervisor.")
    with transaction.atomic():
        get_user_model().objects.select_for_update().get(pk=request.user.pk)
        row=Attempt.objects.filter(user=request.user,version=VERSION,section=section).first()
        if not row:
            ident=uuid.uuid4();current=now()
            issued,control=(issue_practical if section=="B" else issue_project)(request.user.pk,ident)
            row=Attempt.objects.create(id=ident,user=request.user,version=VERSION,section=section,
                issued=issued,private_control=control,started_at=current,deadline=current+timedelta(minutes=DURATIONS[section]))
    return redirect("learning:cdf_section_attempt",attempt_id=row.pk)

@never_cache
@csrf_protect
@require_http_methods(["GET","POST"])
def attempt_view(request,attempt_id):
    learner(request)
    if request.method=="GET":
        row=get_object_or_404(Attempt,pk=attempt_id,user=request.user,version=VERSION)
        return render_page(request,candidate_context(row))
    with transaction.atomic():
        row=get_object_or_404(Attempt.objects.select_for_update(),pk=attempt_id,user=request.user,version=VERSION)
        action=request.POST.get("action")
        if request.POST.getlist("action")!=[action] or action not in {"save","submit","finalise_expired"}:
            return HttpResponseBadRequest("Invalid action.")
        if row.status!="open":
            return HttpResponse("Attempt locked or not started.",status=409)
        current=now()
        if expire(row,current):
            return redirect("learning:cdf_section_attempt",attempt_id=row.pk)
        if action=="finalise_expired" or (row.section=="D" and row.released_at is None):
            return HttpResponseBadRequest("Not available.")
        if request.POST.getlist("revision")!=[str(row.revision)]:
            return HttpResponse("Stale revision; reload.",status=409)
        try:
            row.answers=parse_answers(row.section,request.POST,row.issued,action=="submit")
        except ValueError as exc:
            return HttpResponseBadRequest(str(exc))
        row.revision+=1
        fields=["answers","revision"]
        if action=="submit":
            row.status="submitted";row.submitted_at=current;fields+=["status","submitted_at"]
        row.save(update_fields=fields)
    return redirect("learning:cdf_section_attempt",attempt_id=row.pk)

@never_cache
@require_safe
def download(request,attempt_id):
    learner(request)
    row=get_object_or_404(Attempt,pk=attempt_id,user=request.user,version=VERSION,section="C")
    data=row.issued["csv"]
    if sha(data)!=row.issued["digest"]:
        return HttpResponse("Dataset integrity check failed.",status=409)
    response=HttpResponse(data.encode("utf-8"),content_type="text/csv; charset=utf-8")
    response["Content-Disposition"]='attachment; filename="cdf-community-data.csv"'
    response["X-Robots-Tag"]="noindex, nofollow, noarchive"
    return response

def projects():
    return Attempt.objects.filter(version=VERSION,section="C",status="submitted",official_grade__total__gte=18)

@never_cache
@csrf_protect
@require_http_methods(["GET","POST"])
def schedule(request):
    reviewer(request)
    if request.method=="GET":
        rows=projects().exclude(user=request.user).exclude(user_id__in=Attempt.objects.filter(version=VERSION,section="D").values("user_id"))
        return render_page(request,dict(schedule=True,projects=rows.values("id","user_id")[:100]))
    try:
        ident=uuid.UUID(field(request.POST,"project",36,True))
        date=parse_datetime(field(request.POST,"scheduled",32,True))
        if date is None or timezone.is_aware(date):
            raise ValueError("Enter a UTC date and time.")
        date=date.replace(tzinfo=utc_timezone.utc)
        if not now()<=date<=now()+timedelta(days=90):
            raise ValueError("Schedule within 90 days.")
    except (ValueError,OverflowError) as exc:
        return HttpResponseBadRequest(str(exc))
    with transaction.atomic():
        project=get_object_or_404(projects().select_for_update(),pk=ident)
        if project.user_id==request.user.pk or not is_participant(project.user) or learning_study_path(project.user) not in {"DS","DE"} or not eligibility(project.user)["eligible"]:
            raise PermissionDenied
        get_user_model().objects.select_for_update().get(pk=request.user.pk)
        if Attempt.objects.filter(version=VERSION,section="D",user=project.user).exists():
            return HttpResponse("Already scheduled.",status=409)
        if Attempt.objects.filter(version=VERSION,section="D",supervisor=request.user,scheduled_at__gt=date-timedelta(minutes=60),scheduled_at__lt=date+timedelta(minutes=60)).exists():
            return HttpResponse("Conflicting supervisor reservation.",status=409)
        ident=uuid.uuid4();issued,control=issue_defence(project.user_id,ident)
        row=Attempt.objects.create(id=ident,user=project.user,version=VERSION,section="D",status="scheduled",
            issued=issued,private_control=control,supervisor=request.user,scheduled_at=date)
    return redirect("learning:cdf_section_review",attempt_id=row.pk)

@never_cache
@require_safe
def queue(request):
    reviewer(request)
    rows=Attempt.objects.filter(version=VERSION,official_grade__isnull=True).exclude(user=request.user).filter(
        Q(section__in=["B","C"],status__in=["submitted","expired"])|
        Q(section__in=["B","C"],status="open",deadline__lte=now())|
        Q(section="D",supervisor=request.user)).order_by("scheduled_at","deadline","pk")[:100]
    return render_page(request,dict(queue=True,rows=rows))

@never_cache
@csrf_protect
@require_http_methods(["GET","POST"])
def review(request,attempt_id):
    reviewer(request)
    with transaction.atomic():
        qs=Attempt.objects.select_for_update() if request.method=="POST" else Attempt.objects
        row=get_object_or_404(qs.exclude(user=request.user),pk=attempt_id,version=VERSION)
        if row.section=="D" and row.supervisor_id!=request.user.pk:
            raise PermissionDenied
        current=now()
        if request.method=="POST":
            action=request.POST.get("action")
            if request.POST.getlist("action")!=[action]:
                return HttpResponseBadRequest("Invalid action.")
            if action=="start" and row.section=="D":
                get_user_model().objects.select_for_update().get(pk=request.user.pk)
                if row.status!="scheduled" or not row.scheduled_at<=current<=row.scheduled_at+timedelta(minutes=30):
                    return HttpResponse("Outside the start window.",status=409)
                if Attempt.objects.filter(section="D",version=VERSION,supervisor=request.user,status="open",deadline__gt=current).exclude(pk=row.pk).exists():
                    return HttpResponse("Another supervised session is active.",status=409)
                if not is_participant(row.user) or not eligibility(row.user)["eligible"] or not projects().filter(user=row.user).exists():
                    raise PermissionDenied
                row.status="open";row.started_at=current;row.deadline=current+timedelta(minutes=30)
                row.save(update_fields=["status","started_at","deadline"])
                return redirect("learning:cdf_section_review",attempt_id=row.pk)
            if action=="release" and row.section=="D":
                if row.status!="open" or row.released_at or current>=row.deadline:
                    return HttpResponse("Coding cannot be released.",status=409)
                try:
                    row.oral_evidence=field(request.POST,"oral_evidence",4000,True)
                except ValueError as exc:
                    return HttpResponseBadRequest(str(exc))
                row.released_at=current
                row.save(update_fields=["oral_evidence","released_at"])
                return redirect("learning:cdf_section_review",attempt_id=row.pk)
            if action!="grade":
                return HttpResponseBadRequest("Invalid action.")
            if row.status=="scheduled" or (row.status=="open" and current<row.deadline):
                raise PermissionDenied("Review only after submission or expiry.")
            if result(row):
                return HttpResponse("Grade already recorded.",status=409)
            try:
                marks,evidence,feedback=parse_grade(row.section,request.POST)
                if row.section=="C" and sum(marks.values()) and (not COMMIT.fullmatch(row.answers.get("repository","")) or row.answers.get("digest")!=row.issued["digest"]):
                    raise ValueError("Pinned repository and digest required for positive project grades.")
                if row.section=="D" and ((marks["d1"] and not row.oral_evidence) or (marks["d2"] and not row.released_at)):
                    raise ValueError("Cannot award marks for unobserved defence or unreleased coding.")
            except ValueError as exc:
                return HttpResponseBadRequest(str(exc))
            expire(row,current)
            Grade.objects.create(attempt=row,reviewer=request.user,marks=marks,verification=evidence,total=sum(marks.values()),feedback=feedback)
            return redirect("learning:cdf_section_review",attempt_id=row.pk)
        expired=row.status=="open" and current>=row.deadline
        ready=row.status in {"submitted","expired"} or expired
        if row.section!="D" and not ready:
            raise PermissionDenied("Review only after submission or expiry.")
        # The supervisor sees project-specific oral prompts but not the live challenge until release.
        oral=row.issued.get("oral_prompts",[]) if row.section=="D" else []
        context=dict(review=True,section=row.section,title=title(row.section),attempt_id=row.pk,
            status=row.status,deadline=row.deadline,scheduled_at=row.scheduled_at,released_at=row.released_at,
            oral=oral,oral_evidence=row.oral_evidence,ready=ready,expired=expired,result=result(row),
            criteria=CRITERIA[row.section],candidate_id=row.user_id)
        if ready:
            context.update(issued_text=json.dumps(row.issued,indent=2),answers_text=json.dumps(row.answers,indent=2),
                           control_text=json.dumps(row.private_control,indent=2))
        elif row.section=="D":
            project=projects().filter(user=row.user).first()
            context["project_text"]=json.dumps(project.answers,indent=2) if project else ""
        return render_page(request,context)
