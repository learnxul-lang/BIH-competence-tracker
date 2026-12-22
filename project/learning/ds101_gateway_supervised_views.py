"""Assigned assessor, separate oral and live coding sessions. Default disabled."""
from datetime import timedelta, timezone as utc_timezone
import json
import uuid
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import Http404, HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods
from users.access import is_participant, is_assessor, is_administrator, learning_study_path
from users.learning_library import is_learning_host
from .public_learning import enabled, flag
from .prerequisites import participant_foundation
from .ds101_competency import module_verified
from .models import GatewayProjectAttempt, GatewaySupervisedSession, GatewayDefenceGrade, GatewayLiveCodingGrade
from .ds101_gateway_project import VERSION as PROJECT_VERSION, field
from .ds101_gateway_project_views import private_render
from .ds101_gateway_supervised import (VERSION, DEFENCE_MINUTES, CODING_MINUTES,
    SCENARIOS, defence_snapshot, coding_rubric, meeting_url, question_snapshot,
    issue_challenge, parse_coding, parse_marks)

NS="public_learning:ds101_gateway_supervised"

def now():
    return timezone.now()

def gate(request):
    if not is_learning_host(request) or not enabled() or not flag("BIH_DS101_GATEWAY_SUPERVISED_ENABLED"):
        raise Http404

def qualified(user):
    if not is_participant(user) or learning_study_path(user)!="DS":
        return False
    foundation=participant_foundation(user)
    return bool(foundation and foundation["passed"] and all(module_verified(user,m) for m in range(1,7)))

def eligible_assessor(user):
    return is_participant(user) and is_assessor(user) and learning_study_path(user)=="DS"

def verified_projects():
    return GatewayProjectAttempt.objects.filter(version=PROJECT_VERSION,status="submitted",
        official_grade__repository_verified=True,official_grade__total__gte=24)

def verify_project(project):
    if not verified_projects().filter(pk=project.pk).exists() or not qualified(project.user):
        raise PermissionDenied("Verified Section C (at least 24/40) and all prerequisites are required.")

def render_page(request, context):
    response=private_render(request,"ds101_gateway_supervised.html",context)
    response["Content-Security-Policy"]=response["Content-Security-Policy"].replace("img-src 'self'","img-src 'self' blob:")
    return response

def result(model,row):
    return model.objects.filter(session=row).values("total","marks","feedback").first()

def show(request,row,role):
    context=dict(session_id=row.pk,phase=row.phase,scheduled_at=row.scheduled_at,
        meeting_url=row.meeting_url,role=role,defence_deadline=row.defence_deadline,
        coding_deadline=row.coding_deadline,revision=row.revision,
        defence_result=result(GatewayDefenceGrade,row),coding_result=result(GatewayLiveCodingGrade,row))
    # Do not pass the model (contains private prompts and controls) to learner templates.
    if role=="assessor":
        context.update(questions=row.defence_questions,project_answers=row.project.answers,
                       challenge_title=row.challenge["title"],coding_rubric=coding_rubric())
    if row.phase in {"coding","coding_done"}:
        challenge=row.challenge.copy()
        answers=row.coding_answers or dict(code=challenge["starter"],explanation="",evidence="")
        context.update(challenge=challenge,answers=answers,
            remaining=max(0,int((row.coding_deadline-now()).total_seconds())),
            editable=role=="candidate" and row.phase=="coding" and now()<row.coding_deadline,
            expired=row.phase=="coding" and now()>=row.coding_deadline,
            cases=[],q=dict(fixture=challenge["fixture"],fixture_id="live-fixture",language=challenge["language"],
                            editor_id="live-code",cases_id="live-cases",studio_id="live-studio"))
        if role=="assessor" and (row.phase=="coding_done" or context["expired"]):
            context["controls"]=json.dumps(row.private_control,indent=2,sort_keys=True)
    return render_page(request,context)

@never_cache
@csrf_protect
@require_http_methods(["GET","POST"])
def schedule(request):
    gate(request)
    if not is_administrator(request.user):
        raise PermissionDenied
    if request.method=="GET":
        projects=verified_projects().exclude(user=request.user).order_by("submitted_at").values("id","user_id")[:100]
        from users.models import RoleGrant
        assessors=[u for u in get_user_model().objects.filter(
            pk__in=RoleGrant.objects.filter(role=RoleGrant.Role.ASSESSOR).values("user_id"),is_active=True).order_by("username")
            if eligible_assessor(u)]
        return render_page(request,dict(schedule=True,projects=projects,assessors=assessors,scenarios=SCENARIOS))
    try:
        ident=uuid.UUID(field(request.POST,"project_id",36,True))
        assessor_id=int(field(request.POST,"assessor_id",20,True))
        # datetime-local explicitly labelled UTC, not browser local time.
        scheduled=parse_datetime(field(request.POST,"scheduled_at",32,True))
        if scheduled is None or timezone.is_aware(scheduled):
            raise ValueError("Enter a UTC date and time using the scheduling form.")
        scheduled=scheduled.replace(tzinfo=utc_timezone.utc)
        if not now()<=scheduled<=now()+timedelta(days=90):
            raise ValueError("Schedule a future session within 90 days.")
        meet=meeting_url(field(request.POST,"meeting_url",180))
        scenario=field(request.POST,"scenario",20,True)
        if scenario not in SCENARIOS: raise ValueError("Invalid scenario.")
    except (ValueError,OverflowError) as exc:
        return HttpResponseBadRequest(str(exc))
    with transaction.atomic():
        project=get_object_or_404(GatewayProjectAttempt.objects.select_for_update(),pk=ident)
        verify_project(project)
        if project.user_id==request.user.pk:
            raise PermissionDenied("A candidate cannot schedule their own assessment.")
        assessor=get_object_or_404(get_user_model().objects.select_for_update(),pk=assessor_id)
        if assessor.pk==project.user_id or not eligible_assessor(assessor):
            raise PermissionDenied("Choose a different approved DS assessor.")
        row=GatewaySupervisedSession.objects.select_for_update().filter(project=project).first()
        if row and row.phase!="scheduled":
            return HttpResponse("Started sessions cannot be reassigned or rescheduled.",status=409)
        # Reserve a conservative 80-minute window (30-minute start grace,
        # 20-minute defence and 30-minute coding). Active unfinished sessions
        # are checked again at start. Serialize assignments on assessor lock.
        conflicts=GatewaySupervisedSession.objects.filter(assessor=assessor,
            scheduled_at__gt=scheduled-timedelta(minutes=80),
            scheduled_at__lt=scheduled+timedelta(minutes=80)).exclude(project=project)
        if conflicts.exists():
            return HttpResponse("Assessor already has an overlapping session.",status=409)
        if row is None:
            row=GatewaySupervisedSession(id=uuid.uuid4(),project=project,version=VERSION)
        challenge,control=issue_challenge(row.pk,scenario)
        history=list(row.schedule_history)
        if len(history)>=20:
            return HttpResponse("Schedule revision limit reached.",status=409)
        history.append(dict(at=now().isoformat(),by=request.user.pk,assessor=assessor.pk,
                            scheduled_at=scheduled.isoformat(),scenario=scenario))
        row.assessor=assessor;row.scheduled_by=request.user;row.scheduled_at=scheduled
        row.meeting_url=meet;row.defence_questions=defence_snapshot()
        row.challenge=challenge;row.private_control=control;row.schedule_history=history
        row.save()
    return redirect(NS+"_schedule")

@never_cache
@csrf_protect
@require_http_methods(["GET","POST"])
def candidate(request):
    gate(request)
    if request.method!="GET":return HttpResponse(status=405)
    if not qualified(request.user):raise PermissionDenied
    row=GatewaySupervisedSession.objects.filter(project__user=request.user,version=VERSION).order_by("-scheduled_at").first()
    if not row:return render_page(request,dict(waiting=True))
    return redirect(NS+"_candidate",session_id=row.pk)

@never_cache
@csrf_protect
@require_http_methods(["GET","POST"])
def candidate_session(request,session_id):
    gate(request)
    if not qualified(request.user):raise PermissionDenied
    if request.method=="GET":
        row=get_object_or_404(GatewaySupervisedSession,pk=session_id,project__user=request.user,version=VERSION)
        verify_project(row.project)
        return show(request,row,"candidate")
    with transaction.atomic():
        row=get_object_or_404(GatewaySupervisedSession.objects.select_for_update(),pk=session_id,project__user=request.user,version=VERSION)
        verify_project(row.project)
        if row.phase!="coding":return HttpResponse("Coding is not open.",status=409)
        current=now()
        if current>=row.coding_deadline:
            row.phase="coding_done";row.coding_submitted_at=row.coding_deadline
            row.save(update_fields=["phase","coding_submitted_at"])
            return redirect(NS+"_candidate",session_id=row.pk)
        action=request.POST.get("action")
        if request.POST.getlist("action")!=[action] or action not in {"save","submit"}:
            return HttpResponseBadRequest("Invalid action.")
        if request.POST.getlist("revision")!=[str(row.revision)]:
            return HttpResponse("Stale form. Reload saved work.",status=409)
        try:answers=parse_coding(request.POST)
        except ValueError as exc:return HttpResponseBadRequest(str(exc))
        row.coding_answers=answers;row.revision+=1
        fields=["coding_answers","revision"]
        if action=="submit":
            row.phase="coding_done";row.coding_submitted_at=current
            fields+=["phase","coding_submitted_at"]
        row.save(update_fields=fields)
    return redirect(NS+"_candidate",session_id=session_id)

@never_cache
@require_http_methods(["GET"])
def assessor_queue(request):
    gate(request)
    if not eligible_assessor(request.user):raise PermissionDenied
    rows=GatewaySupervisedSession.objects.filter(assessor=request.user,version=VERSION).exclude(project__user=request.user).order_by("scheduled_at").values("id","scheduled_at","phase")[:100]
    return render_page(request,dict(queue=rows))

@never_cache
@csrf_protect
@require_http_methods(["GET","POST"])
def assessor_session(request,session_id):
    gate(request)
    if not eligible_assessor(request.user):raise PermissionDenied
    rows=GatewaySupervisedSession.objects.filter(assessor=request.user,version=VERSION).exclude(project__user=request.user)
    if request.method=="GET":
        row=get_object_or_404(rows,pk=session_id)
        verify_project(row.project)
        return show(request,row,"assessor")
    with transaction.atomic():
        # Serialize phase starts for this assessor with scheduling.
        get_user_model().objects.select_for_update().get(pk=request.user.pk)
        row=get_object_or_404(rows.select_for_update(),pk=session_id)
        verify_project(row.project)
        action=request.POST.get("action");current=now()
        if request.POST.getlist("action")!=[action]:return HttpResponseBadRequest("Invalid action.")
        try:
            if action=="questions" and row.phase=="scheduled":
                row.defence_questions=question_snapshot(request.POST)
                row.save(update_fields=["defence_questions"])
            elif action=="start_defence" and row.phase=="scheduled":
                if not row.scheduled_at<=current<=row.scheduled_at+timedelta(minutes=30):
                    return HttpResponse("Start within the scheduled window or request rescheduling.",status=409)
                if GatewaySupervisedSession.objects.filter(assessor=request.user,phase__in=["defence","defence_done","coding"]).exclude(pk=row.pk).exists():
                    return HttpResponse("Complete the previous active session before starting another.",status=409)
                row.phase="defence";row.defence_started_at=current
                row.defence_deadline=current+timedelta(minutes=DEFENCE_MINUTES)
                row.save(update_fields=["phase","defence_started_at","defence_deadline"])
            elif action=="finish_defence" and row.phase=="defence":
                if current<row.defence_started_at:
                    return HttpResponse("Defence has not begun.",status=409)
                marks,evidence,feedback=parse_marks(request.POST,row.defence_questions)
                GatewayDefenceGrade.objects.create(session=row,reviewer=request.user,marks=marks,verification=evidence,total=sum(marks.values()),feedback=feedback)
                row.phase="defence_done";row.save(update_fields=["phase"])
            elif action=="start_coding" and row.phase=="defence_done":
                row.phase="coding";row.coding_started_at=current
                row.coding_deadline=current+timedelta(minutes=CODING_MINUTES)
                row.save(update_fields=["phase","coding_started_at","coding_deadline"])
            elif action=="finalise_expired" and row.phase=="coding" and current>=row.coding_deadline:
                row.phase="coding_done";row.coding_submitted_at=row.coding_deadline
                row.save(update_fields=["phase","coding_submitted_at"])
            elif action=="grade_coding" and (row.phase=="coding_done" or (row.phase=="coding" and current>=row.coding_deadline)):
                if GatewayLiveCodingGrade.objects.filter(session=row).exists():
                    return HttpResponse("Official grade already recorded.",status=409)
                marks,evidence,feedback=parse_marks(request.POST,coding_rubric())
                if row.phase=="coding":
                    row.phase="coding_done";row.coding_submitted_at=row.coding_deadline
                    row.save(update_fields=["phase","coding_submitted_at"])
                GatewayLiveCodingGrade.objects.create(session=row,reviewer=request.user,marks=marks,verification=evidence,total=sum(marks.values()),feedback=feedback)
            else:
                return HttpResponse("Action not allowed in current phase.",status=409)
        except ValueError as exc:
            return HttpResponseBadRequest(str(exc))
    return redirect(NS+"_assessor",session_id=session_id)
