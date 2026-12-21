"""Private, read-only competence reporting; never infer a grade from learning activity."""
from urllib.parse import urlencode

from django.core.paginator import Paginator
from django.db.models import Avg, Count, F, IntegerField, OuterRef, Q, Subquery
from django.urls import reverse

from users.access import learning_profile, learning_study_path, unrestricted_learning
from users.forms import User_Registration_Form
from .catalog import DEPARTMENTS
from .foundation_v3 import LESSON_KEY, REVISION, PASS_MARK, THRESHOLD, snapshot, curriculum
from .models import LessonSubmission, SubmissionGrade, PersonalLesson


def rubric_dimensions(grade):
    if grade is None:
        return []
    rows = [
        ("Practical ability", grade.practical, 60),
        ("Technical defence", grade.defence, 30),
        ("Documentation and modification", grade.documentation, 10),
    ]
    best = max(value / maximum for _, value, maximum in rows)
    worst = min(value / maximum for _, value, maximum in rows)
    return [{"label": label, "score": value, "maximum": maximum,
             "percent": round(value * 100 / maximum),
             "observation": ("Joint highest / lowest relative score" if best == worst else
                             "Highest relative score" if value / maximum == best else
                             "Review priority" if value / maximum == worst else "")}
            for label, value, maximum in rows]


def competence_context(request, revision, current, gate):
    user = request.user
    profile = learning_profile(user)
    # Historical evidence remains private and readable, even if no longer editable.
    records = LessonSubmission.objects.filter(user=user)
    latest = SubmissionGrade.objects.filter(submission_id=OuterRef("pk")).order_by("-id")
    annotated = records.annotate(latest_grade_id=Subquery(latest.values("pk")[:1], output_field=IntegerField()))
    submitted = annotated.filter(status="submitted")
    assessed = submitted.filter(latest_grade_id__isnull=False)
    grades = SubmissionGrade.objects.filter(pk__in=assessed.values("latest_grade_id")).select_related("submission")
    totals = grades.annotate(score=F("practical")+F("defence")+F("documentation"))
    stats = totals.aggregate(average=Avg("score"), assessed=Count("pk"))
    newest = grades.order_by("-created_at", "-pk").first()
    trend = list(reversed(list(grades.order_by("-created_at", "-pk")[:12])))
    counts = {"draft": records.filter(status="draft").count(),
              "pending": submitted.filter(latest_grade_id__isnull=True).count(),
              "assessed": stats["assessed"]}
    tab = request.GET.get("view", "overview")
    if tab not in {"overview", "skills", "journey", "evidence"}:
        tab = "overview"
    status = request.GET.get("status", "all")
    if status not in {"all", "draft", "pending", "assessed"}:
        status = "all"
    query = request.GET.get("q", "").strip()[:120]
    filtered = annotated
    if status == "draft":
        filtered = filtered.filter(status="draft")
    elif status == "pending":
        filtered = filtered.filter(status="submitted", latest_grade_id__isnull=True)
    elif status == "assessed":
        filtered = filtered.filter(status="submitted", latest_grade_id__isnull=False)
    if query:
        filtered = filtered.filter(Q(activity_title__icontains=query) | Q(lesson_title__icontains=query))
    page = Paginator(filtered.order_by("-updated_at", "-pk"), 20).get_page(request.GET.get("page", 1))
    visible = list(page.object_list)
    visible_grades = SubmissionGrade.objects.in_bulk([r.latest_grade_id for r in visible if r.latest_grade_id])
    units = snapshot(user) if gate else []
    foundation_links = {}
    milestones = []
    for unit in units:
        record = unit["record"]
        if record and unit["unlocked"]:
            foundation_links[record.pk] = reverse("learning:foundation_v3", args=[unit["key"]]) + "?stage=" + ("results" if record.status == "submitted" else "lab")
        if unit["kind"] == "lab":
            continue
        members = [row for row in units if row["phase"] == unit["phase"]]
        available = any(row["unlocked"] for row in members)
        if unit["complete"]:
            state = "Passed"
        elif record and record.status == "submitted":
            state = "Awaiting assessment" if unit["mark"] is None else "Reassessment required"
        elif not available:
            state = "Locked"
        else:
            state = "In progress" if any(row["progress"] or row["record"] for row in members) else "Available"
        next_row = next((row for row in members if row["unlocked"] and not row["complete"]), None)
        target = unit if unit["unlocked"] else next_row
        milestones.append({"title": curriculum()["phases"][unit["phase"]-1] if unit["kind"] == "phase" else "Final capstone",
                           "state": state, "mark": unit["mark"],
                           "url": reverse("learning:foundation_v3", args=[target["key"]]) if target and target["unlocked"] else None})
    from .ds101_competency import LESSON_KEY as DS101_KEY, catalogue as ds101_catalogue, route as ds101_route
    ds101_revision, _ = ds101_catalogue()
    ds101_m02_revision, _ = ds101_catalogue(2)
    ds101_revisions = {DS101_KEY: ds101_revision, "ds101-module-02":ds101_m02_revision, "ds101-module-03":ds101_catalogue(3)[0],"ds101-module-04":ds101_catalogue(4)[0],"ds101-module-05":ds101_catalogue(5)[0],"ds101-module-06":ds101_catalogue(6)[0]}
    def resume_url(record):
        if record.lesson_key in ds101_revisions and record.revision == ds101_revisions[record.lesson_key] and (unrestricted_learning(user) or learning_study_path(user) == "DS"):
            if record.status == "submitted":
                return reverse("learning:grade_results", args=[record.pk])
            return ds101_route(record.activity_key.split("-",1)[0], int(record.lesson_key.rsplit("-",1)[1]))
        if record.pk in foundation_links:
            return foundation_links[record.pk]
        if record.revision == revision and record.lesson_key in current:
            return reverse("learning:lesson", args=[record.lesson_key]) + "#submission-" + record.activity_key
        return None

    for record in visible:
        record.latest_grade = visible_grades.get(record.latest_grade_id) if record.status == "submitted" else None
        record.display_state = "Draft" if record.status == "draft" else "Assessed" if record.latest_grade is not None else "Awaiting assessment"
        record.resume_url = resume_url(record)
        record.version_label = ("Current DS101 competency module" if record.lesson_key in ds101_revisions and record.revision == ds101_revisions[record.lesson_key] else
                                "Current foundation course" if record.lesson_key == LESSON_KEY and record.revision == REVISION and gate else
                                "Current source version" if record.revision == revision else "Historical source version")
        if not record.resume_url:
            record.version_label += " · workspace unavailable"
    # Only a real editable draft may be resumed.
    resume = next(((record, url) for record in records.filter(status="draft").order_by("-updated_at", "-pk")[:200]
                   if (url := resume_url(record))), None)
    complete = PersonalLesson.objects.filter(user=user, revision=revision, lesson_key__in=current, progress="completed").count()
    def evidence_url(**kwargs):
        return "?" + urlencode({"view": "evidence", "status": status, "q": query, **kwargs})
    return {
        "display_name": (getattr(profile, "full_name", "") or user.get_full_name() or "Participant").strip(),
        "department_name": "All departments" if unrestricted_learning(user) else DEPARTMENTS.get(learning_study_path(user), "Unassigned study path"),
        "level_name": "All levels" if unrestricted_learning(user) else dict(User_Registration_Form.LEVELS).get(getattr(profile, "level", None), "Not assigned"),
        "active_view": tab, "status_filter": status, "query": query,
        "view_links": [{"key": key, "label": label, "url": "?view=" + key} for key, label in
                       [("overview","Overview"),("skills","Assessment"),("journey","Progress"),("evidence","Submissions")]],
        "filters": [{"key": key, "label": label, "url": evidence_url(status=key)} for key, label in
                    [("all","All"),("draft","Drafts"),("pending","Awaiting assessment"),("assessed","Assessed")]],
        "counts": counts, "average": round(stats["average"], 1) if stats["average"] is not None else None,
        "latest": newest, "dimensions": rubric_dimensions(newest), "trend": trend,
        "pass_mark": PASS_MARK, "practice_threshold": THRESHOLD, "foundation_gate": gate,
        "milestones": milestones, "completed_count": complete, "published_count": len(current),
        "completion_percent": round(100 * complete / len(current)) if current else None,
        "records": visible, "page": page, "result_count": page.paginator.count,
        "previous_url": evidence_url(page=page.previous_page_number()) if page.has_previous() else None,
        "next_url": evidence_url(page=page.next_page_number()) if page.has_next() else None,
        "resume_record": resume[0] if resume else None, "resume_url": resume[1] if resume else None,
    }
