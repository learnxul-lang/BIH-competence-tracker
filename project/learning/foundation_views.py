"""V3 unified course workspace; all writes are authenticated, CSRF-protected and scoped."""
import random
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from users.access import learning_access, administrator_required, unrestricted_learning, learning_study_path
from .activity_views import valid_evidence
from .foundation_v3 import (VERSION, REVISION, LESSON_KEY, THRESHOLD, PASS_MARK,
    snapshot, curriculum, practice_feedback, activity_key)
from .models import FoundationUnitProgress, FoundationPracticeAttempt, LessonSubmission, PythonExercise
from .python_views import studio_response
from .lab01_challenge import (TITLE as LAB01_TITLE, REQUIREMENTS as LAB01_REQUIREMENTS,
    active_unit as lab_active_unit, attempt_defaults, is_enhanced_record)

STAGES=("learn","demo","practice","lab","results")
VISUALS={"lab-09":"numpy-array","lab-13":"project-heatmap","lab-16":"participant-table",
         "lab-23":"cleaning-workflow","lab-24":"database-relations","lab-26":"chart-selection",
         "lab-28":"eda-scatter"}

def locate(rows, key):
    return next((r for r in rows if r["key"]==key),None)

def route(key,stage):
    return reverse("learning:foundation_v3",args=[key])+"?stage="+stage

def scoped(request):
    if not unrestricted_learning(request.user) and learning_study_path(request.user) not in {"DS","DE"}:
        raise PermissionDenied("Data pathway participants only.")

def error(message,status=400):
    return JsonResponse({"error":message},status=status)

def resume(rows):
    opened=[u for u in rows if u["unlocked"]]
    unfinished=next((u for u in opened if not u["complete"]),None)
    return unfinished or opened[-1]

@never_cache
def foundation_entry(request):
    """Send anonymous readers to the public course, not the member workspace."""
    from .public_learning import enabled
    if request.method in ("GET", "HEAD") and not request.user.is_authenticated and enabled():
        return redirect("public_learning:guest_home")
    return foundation_home(request)


@learning_access
@never_cache
@require_http_methods(["GET","POST"])
def foundation_home(request):
    scoped(request)
    if request.method!="GET":
        return error("Use the unit workspace.",405)
    rows=snapshot(request.user)
    unit=resume(rows)
    progress=unit["progress"]
    if unit["record"] and unit["record"].status=="submitted":
        stage="results"
    elif unit["lab_open"] and (unit["kind"]!="lab" or unit["mastered"]):
        stage="lab"
    elif progress and progress.demonstrated:
        stage="practice"
    elif progress and progress.learned:
        stage="demo"
    else:
        stage="learn"
    return redirect(route(unit["key"],stage))

@learning_access
@never_cache
@require_http_methods(["GET","POST"])
def foundation_workspace(request,key):
    scoped(request)
    if request.method=="POST":
        # Serialize learner writes, including repeat submissions and autosaves.
        with transaction.atomic():
            get_user_model().objects.select_for_update().get(pk=request.user.pk)
            rows=snapshot(request.user)
            unit=locate(rows,key)
            if unit is None:
                raise Http404
            if not unit["unlocked"]:
                raise PermissionDenied("Complete preceding activities first.")
            if request.POST.get("version")!=VERSION:
                return error("Course version changed. Reload.",409)
            action=request.POST.get("action")
            progress,_=FoundationUnitProgress.objects.get_or_create(user=request.user,version=VERSION,unit=key)
            if action=="learn":
                if unit["kind"]!="lab":
                    return error("Not a lesson.")
                progress.learned=True
                progress.last_stage="demo"
            elif action=="demo":
                if unit["kind"]!="lab" or (not unrestricted_learning(request.user) and not progress.learned):
                    raise PermissionDenied("Finish the lesson first.")
                progress.demonstrated=True
                progress.last_stage="practice"
            elif action=="practice":
                if unit["kind"]!="lab" or (not unrestricted_learning(request.user) and (not progress.learned or not progress.demonstrated)):
                    raise PermissionDenied("Finish the lesson and demonstration first.")
                answers={q["id"]:request.POST.get(q["id"],"") for q in unit["questions"]}
                if any(len(value)>1500 for value in answers.values()) or any(not value.strip() for value in answers.values()):
                    return error("Answer every question (maximum 1,500 characters each).")
                feedback=practice_feedback(unit,answers)
                correct=sum(row["correct"] for row in feedback)
                FoundationPracticeAttempt.objects.create(user=request.user,version=VERSION,unit=key,
                    answers=answers,correct=correct,total=len(feedback))
                progress.last_stage="practice"
            elif action in {"draft","submit","retry","upgrade_lab"}:
                if not unit["lab_open"]:
                    raise PermissionDenied("Practice mastery required.")
                record=unit["record"]
                if action=="retry":
                    if not record or record.status!="submitted" or unit["mark"] is None or unit["mark"]>=PASS_MARK:
                        return error("Reassessment is available after a failed official assessment.",409)
                    number=unit["attempt_no"]+1
                    exercise=PythonExercise.objects.create(lesson_key=LESSON_KEY,revision=REVISION,
                        activity_key=activity_key(key,number),**attempt_defaults(unit))
                    LessonSubmission.objects.create(user=request.user,lesson_key=LESSON_KEY,revision=REVISION,
                        activity_key=activity_key(key,number),activity_title=unit["title"],
                        lesson_title="Common Data Foundations",python_exercise=exercise,
                        answer=record.answer,evidence_url=record.evidence_url)
                    progress.last_stage="lab"
                else:
                    if action=="upgrade_lab" and (key!="lab-01" or not record or is_enhanced_record(record)):
                        return error("No legacy Lab 01 draft to upgrade.",409)
                    if record and record.status=="submitted":
                        return error("Submitted work is locked.",409)
                    if request.POST.get("attempt")!=str(unit["attempt_no"]):
                        return error("Attempt changed. Reload.",409)
                    answer=request.POST.get("answer","")
                    evidence=request.POST.get("evidence_url","").strip()
                    report=request.POST.get("practice_report","")
                    if len(answer)>16000 or len(report)>4000 or not valid_evidence(evidence):
                        return error("Invalid answer or GitHub evidence.")
                    if action=="submit" and not (answer.strip() or evidence):
                        return error("Write your solution or provide evidence.")
                    if not record:
                        akey=activity_key(key,unit["attempt_no"])
                        exercise=PythonExercise.objects.create(lesson_key=LESSON_KEY,revision=REVISION,
                            activity_key=akey,**attempt_defaults(unit))
                        record=LessonSubmission(user=request.user,lesson_key=LESSON_KEY,revision=REVISION,
                            activity_key=akey,activity_title=unit["title"],lesson_title="Common Data Foundations",
                            python_exercise=exercise)
                    if action=="upgrade_lab":
                        # Keep the draft code/evidence, but pin a fresh exercise and clear its obsolete report.
                        record.python_exercise=PythonExercise.objects.create(lesson_key=LESSON_KEY,revision=REVISION,
                            activity_key=record.activity_key,**attempt_defaults(unit))
                        report=""
                    record.answer,record.evidence_url,record.practice_report=answer,evidence,report
                    if action=="submit":
                        record.status="submitted"
                        record.submitted_at=timezone.now()
                    record.save()
                    progress.last_stage="results" if action=="submit" else "lab"
            else:
                return error("Invalid action.")
            progress.save()
            if action=="draft" and request.headers.get("X-Foundation-Autosave")=="1":
                return JsonResponse({"saved":True})
            return redirect(route(key,progress.last_stage))

    rows=snapshot(request.user)
    unit=locate(rows,key)
    if unit is None:
        raise Http404
    if not unit["unlocked"]:
        return studio_response(request,"foundation_v3_locked.html",{"unit":unit,"resume_url":route(resume(rows)["key"],"learn")},status=403)
    p=unit["progress"]
    allowed=["lab","results"] if unit["kind"]!="lab" else ["learn"]+(["demo"] if p and p.learned else [])+(["practice"] if p and p.demonstrated else [])+(["lab","results"] if unit["lab_open"] else [])
    if unrestricted_learning(request.user) and unit["kind"]=="lab":
        allowed=list(STAGES)
    stage=request.GET.get("stage",p.last_stage if p else allowed[0])
    if stage not in allowed:
        return redirect(route(key,allowed[-1]))
    history=[]
    feedback=[]
    questions=[]
    if unit["kind"]=="lab":
        attempts=FoundationPracticeAttempt.objects.filter(user=request.user,version=VERSION,unit=key)
        history=list(attempts[:10])
        if history:
            feedback=practice_feedback(unit,history[0].answers)
        # Shuffle display only; canonical IDs and correct answers remain server-side.
        questions=[{k:v for k,v in q.items() if k not in {"answer","hint"}} for q in unit["questions"]]
        for question in questions:
            if question["kind"]=="choice":
                question["choices"]=random.sample(question["choices"],len(question["choices"]))
        random.shuffle(questions)
        missed={row["id"] for row in feedback if not row["correct"]}
        for question in questions:
            question["revision_needed"]=question["id"] in missed
            question["concept_hint"]=unit["concept"]
        questions.sort(key=lambda q:not q["revision_needed"])
    record=unit["record"]
    grade=record.grades.first() if record and record.status=="submitted" else None
    next_unit=rows[rows.index(unit)+1] if rows.index(unit)+1<len(rows) else None
    previous=rows[rows.index(unit)-1] if rows.index(unit)>0 else None
    groups=[]
    for i,name in enumerate([*curriculum()["phases"],"Final capstone"],1):
        items=[row for row in rows if row["phase"]==i]
        groups.append({"name":name,"items":items,"done":sum(r["complete"] for r in items),"total":len(items)})
    from .bilm import render_bilm
    from .foundation_teaching import for_unit, guided_for_unit, companion_videos
    from .mastery import supplement, VERSION as MASTERY_VERSION, schema_ready
    from .models import MasteryContentReview
    teaching=for_unit(unit)
    guided=guided_for_unit(unit)
    videos=companion_videos(unit) if stage=="learn" else []
    ready=unit["kind"]=="lab" and schema_ready()
    reviewed=MasteryContentReview.objects.filter(version=MASTERY_VERSION,unit=key,approved=True).first() if ready else None
    if videos and reviewed:
        expanded=[]
        for video in videos:
            ranges=reviewed.video_segments.get(video["id"],[])
            if isinstance(ranges,dict):
                ranges=[ranges]
            if ranges:
                for segment in ranges:
                    expanded.append({**video,"segment":segment,"url":video["url"]+"&t="+str(segment["start"])+"s"})
            else:
                expanded.append(video)
        videos=expanded
    visual=render_bilm(VISUALS[key]) if stage=="demo" and key in VISUALS else ""
    context={"unit":unit,"groups":groups,"stage":stage,"tabs":[{"name":s,"allowed":s in allowed} for s in STAGES if unit["kind"]=="lab" or s in {"lab","results"}],
        "superadmin_access":unrestricted_learning(request.user),"version":VERSION,"questions":questions,"history":history,"feedback":feedback,
        "practice_draft_key":f"bih-practice:{request.user.pk}:{VERSION}:{key}:{history[0].pk if history else 0}",
        "next_label": {"learn":"Finish learning","demo":"Complete demonstration","practice":"Reach practice mastery","lab":"Submit your solution","results":"Submit work first"},
        "practice_threshold":THRESHOLD,"pass_mark":PASS_MARK,
        "completed":sum(r["kind"]=="lab" and r["complete"] for r in rows),
        "mastered":sum(r["kind"]=="lab" and r["mastered"] for r in rows),
        "phases_passed":sum(r["kind"]=="phase" and r["complete"] for r in rows),
        "capstone_passed":rows[-1]["complete"],"record":record,"grade":grade,"next_unit":next_unit,"previous":previous,
        "teaching":teaching,"mastery_note":supplement(unit) if reviewed else None, "mastery_pending":ready and not reviewed,"guided":guided,"videos":videos,"visual":visual,"cases":unit.get("tests",[]) if stage=="lab" else [],"studio_id":"foundation-studio",
        "studio_cases_id":"foundation-cases","python_target":"foundation-code"}
    if stage == "lab" and key == "lab-01":
        selected = lab_active_unit(unit, record)
        context["unit"] = selected
        context["cases"] = selected["tests"]
        context["lab01_enhanced"] = selected is not unit
        context["lab01_upgrade_available"] = bool(record and record.status != "submitted" and not is_enhanced_record(record))
        context["lab01_title"] = LAB01_TITLE
        context["lab01_requirements"] = LAB01_REQUIREMENTS
    from .public_learning import enabled as v4_enabled
    from .foundation_expanded import module_zero_links
    context["module_zero_links"] = module_zero_links()
    from .roadmap import foundation_modules
    from .course_contents import course_contents
    context["unified_course_contents"] = course_contents(
        foundation_modules(request.user, True, rows=rows), context["module_zero_links"], key)
    context["v4_learning_available"]=v4_enabled()
    from .public_learning import flag, enabled
    from users.learning_library import is_learning_host
    from .cdf_pilot import pilot_available
    context["cdf_gateway_available"] = enabled() and is_learning_host(request) and pilot_available(request.user) and not unrestricted_learning(request.user)
    if unit["kind"] == "capstone":
        import re
        context["capstone_task_sections"] = re.split(r"(?<=\.)\s+", unit["task"].strip())
    # Draft V5 material does not enter POST handling, scoring or unlock checks.
    if unit["kind"] == "lab" and stage in {"practice", "lab"}:
        from .curriculum_v5 import practice_review, proposed_lab, executable_core_preview
        if stage == "practice":
            context["v5_independent_practice"] = practice_review(key)
        elif request.user.is_superuser:
            context["v5_proposed_lab"] = proposed_lab(key)
            context["v5_executable_lab"] = executable_core_preview(key) if request.GET.get("v5_preview") == "1" else None
    if request.user.is_superuser and stage == "lab" and unit["kind"] in {"phase", "capstone"}:
        from .curriculum_v5 import professional_review
        proposals = professional_review()
        if unit["kind"] == "capstone":
            context["v5_milestone_review"] = proposals["capstone"]["proposed_evidence"]
        else:
            # Phase identity is stable in the official curriculum; do not alter its task.
            phase_key = key.rsplit("-", 1)[-1]
            if phase_key.isdigit():
                proposal = next((r for r in proposals["phase_assessments"] if r["phase"] == int(phase_key)), None)
                if proposal:
                    context["v5_milestone_review"] = [proposal["proposed_evidence"]]
    if stage == "learn":
        from .foundation_expanded import assessed_notes
        context["expanded_notes"] = assessed_notes(key)
        if key == "lab-06":
            context["dictionary_depth"] = next((n for n in context["expanded_notes"] if n["id"] == "depth-lab-06"), None)
            context["expanded_notes"] = [n for n in context["expanded_notes"] if n["id"] != "depth-lab-06"]
        context["v22_source_active"] = any(n.get("source") for n in context["expanded_notes"])
        if context["v22_source_active"]:
            from .v22_source import private_pack, unit_private_runtime
            context["v22_private_available"] = bool(private_pack())
            context["v22_private_runtime"] = bool(unit_private_runtime(key))
    response = studio_response(request,"foundation_v3_workspace.html",context)
    # The official player is permitted only on teaching pages with curated videos.
    # Do not relax the Python runtime or any other page's content security policy.
    if videos and stage == "learn":
        response["Content-Security-Policy"] = response["Content-Security-Policy"].replace(
            "frame-src 'self';", "frame-src 'self' https://www.youtube-nocookie.com;").replace(
            "img-src 'self';", "img-src 'self' https://i.ytimg.com;")
        # YouTube requires an identifying origin referrer for embedded playback.
        # Only the origin is disclosed, never the learner's lesson path or query.
        response["Referrer-Policy"] = "strict-origin"
    return response


@learning_access
@never_cache
@require_http_methods(["GET", "HEAD"])
def v22_source_runtime(request, key):
    scoped(request)
    unit = locate(snapshot(request.user), key)
    if unit is None or unit["kind"] != "lab":
        raise Http404
    if not unit["unlocked"]:
        raise PermissionDenied("Complete preceding activities first.")
    from .v22_source import unit_private_runtime
    code = unit_private_runtime(key)
    if not code:
        raise Http404
    response = HttpResponse(code, content_type="application/javascript; charset=utf-8")
    response["X-Content-Type-Options"] = "nosniff"
    response["X-Robots-Tag"] = "noindex, nofollow"
    response["Cache-Control"] = "private, no-store"
    return response


@administrator_required
@never_cache
@require_http_methods(["GET"])
def question_bank(request):
    # Versioned, reviewed curriculum in Git; no mutable questions in an active course.
    return studio_response(request,"foundation_v3_bank.html",{"labs":curriculum()["labs"],"version":VERSION})


@learning_access
@never_cache
@require_http_methods(["GET", "HEAD"])
def foundation_topic(request, topic):
    """Read-only topic page retaining the source unit’s original access gate."""
    scoped(request)
    from .foundation_expanded import PREPARATORY_KEYS, SETUP_KEY, PROJECT_TOPICS, topic_owner, preparatory_links, expanded_notes, module_zero_links
    if topic not in (*PREPARATORY_KEYS, *PROJECT_TOPICS) or not preparatory_links((topic,)):
        raise Http404
    rows = snapshot(request.user)
    owner = topic_owner(topic)
    original_unit = locate(rows, owner)
    if not original_unit or not original_unit["unlocked"]:
        raise PermissionDenied("Complete preceding activities first.")
    note = next((n for n in expanded_notes(owner) if n["id"] == topic), None)
    if note is None:
        raise Http404
    from .roadmap import foundation_modules
    from .course_contents import course_contents, adjacent_lessons
    from .v22_source import private_pack, unit_private_runtime
    modules = course_contents(foundation_modules(request.user, True, rows=rows), module_zero_links(), topic)
    previous, following = adjacent_lessons(modules, topic)
    from .curriculum_v5 import depth_note
    supplement_note = depth_note(topic)
    response = studio_response(request, "foundation_topic.html", {
        "key": topic, "title": preparatory_links((topic,))[0]["title"],
        "module_label": ("Module 11 — Professional Data+ Preparation" if topic in PROJECT_TOPICS else
                         "Module 01 — Python Programming" if topic == SETUP_KEY else "Module 00 — Introduction to Data"),
        "expanded_notes": [note] + ([supplement_note] if supplement_note else []), "unified_course_contents": modules,
        "v22_source_active": bool(note.get("source")), "v22_private_available": bool(private_pack()),
        "v22_private_runtime": bool(note.get("source") and unit_private_runtime(owner)),
        "runtime_unit": owner,
        "standalone_topic": True,
        "previous": previous if previous and previous.get("url") else None,
        "following": following if following and following.get("url") else None,
    })
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response
