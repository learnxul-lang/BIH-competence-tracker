"""Participant-only dashboard metrics, scoped to current published lessons."""
from django.db.models import OuterRef, Subquery, F, IntegerField, Avg, Count
from django.urls import reverse
from learning.catalog import available_items, DEPARTMENTS
from learning.prerequisites import foundation_status, locked, archived_foundation
from learning.models import LessonReview, PersonalLesson, LessonChecklist, LessonSubmission, SubmissionGrade
from users.forms import User_Registration_Form
from users.access import is_administrator, is_assessor, unrestricted_learning


def learning_journey(user, gate, resume):
    """Link only to real course stages; never infer competence from lesson ticks."""
    library = reverse("learning:content_list")
    studio = reverse("learning:engineering_studio")
    results = reverse("learning:my_submissions")
    if gate and not gate["passed"] and not gate.get("bypass"):
        from learning.foundation_v3 import snapshot
        rows = snapshot(user)
        opened = [row for row in rows if row["unlocked"]]
        unit = next((row for row in opened if not row["complete"]), None)
        unit = unit or (opened[-1] if opened else None)
        if unit:
            progress = unit["progress"]
            is_lab = unit["kind"] == "lab"
            learned = bool(progress and progress.learned)
            demonstrated = bool(progress and progress.demonstrated)
            mastered = unit["mastered"]
            lab_open = unit["lab_open"]
            record = unit["record"]
            submitted = bool(record and record.status == "submitted")
            base = reverse("learning:foundation_v3", args=[unit["key"]])
            stages = [
                ("Learn", "Understand the concept before attempting activities.", "learn", is_lab, learned),
                ("Demonstration", "See how the concept works in an example.", "demo", is_lab and learned, demonstrated),
                ("Practice", "Answer practice questions and build mastery.", "practice", is_lab and demonstrated, mastered),
                ("Practical lab", "Apply your knowledge and submit practical evidence.", "lab", lab_open, submitted),
                ("Assessment", "View official feedback and results after submitting your lab.", "results", lab_open and submitted, unit["mark"] is not None),
            ]
            if not is_lab:
                stages = [("Assessment", "Complete the current phase assessment or capstone.", "lab", lab_open, submitted)]
            # A submitted lab is not an official pass; keep completion language specific.
            current = next((stage[2] for stage in stages if stage[3] and not stage[4]), None)
            if submitted and lab_open and current is None:
                current = "results"
            links = [{"title": title, "description": description,
                      "url": base + "?stage=" + key if allowed else None,
                      "state": ("Submitted" if key == "lab" and submitted else "Recorded" if done else "Current" if key == current else "Available" if allowed else "Locked"),
                      "current": key == current, "key": key}
                     for title, description, key, allowed, done in stages]
            if not is_lab and lab_open and submitted:
                links.append({"title": "Results", "description": "View submitted work and official feedback when available.",
                              "url": base + "?stage=results", "state": "Current" if current == "results" else "Available",
                              "current": current == "results", "key": "results"})
            return {"foundation": True, "unit_title": unit["title"], "steps": links,
                    "continue_url": base + "?stage=" + (current or ("learn" if is_lab else "lab")),
                    "next_label": {"learn":"Learn","demo":"Demonstration","practice":"Practice","lab":"Laboratory" if is_lab else "Assessment","results":"Results"}.get(current, "Review"),
                    "action_label": "View results" if current == "results" else "Continue learning"}
        return {"foundation": True, "unit_title": "Common Data Foundations", "steps": [],
                "continue_url": reverse("learning:foundation_v3_home")}
    lesson = reverse("learning:lesson", args=[resume["key"]]) if resume else library
    return {"foundation": False, "unit_title": resume["title"] if resume else None,
            "continue_url": lesson, "steps": [
                {"title": "Learn", "description": "Study the published explanations and concepts.", "url": lesson, "key": "learn", "state": ""},
                {"title": "Demonstration", "description": "Open the lesson for examples and approved videos, where available.", "url": lesson, "key": "demo", "state": ""},
                {"title": "Practice", "description": "Apply what you learned in lesson activities or Engineering Studio.", "url": studio, "key": "practice", "state": ""},
                {"title": "Assessment", "description": "Review submitted evidence and official assessment results.", "url": results, "key": "lab", "state": ""},
            ]}


def participant_context(user, profile):
    revision, items = available_items(profile.study_path, administrator=unrestricted_learning(user))
    reviews = dict(LessonReview.objects.filter(revision=revision).values_list("lesson_key", "status"))
    visible = {item["key"]: item for item in items if reviews.get(item["key"]) != "blocked" and not archived_foundation(item)}
    gate = foundation_status(user, profile.study_path)
    published = {key: item for key, item in visible.items() if reviews.get(key) == "published" and not locked(item, gate)}
    personal = {row.lesson_key: row for row in PersonalLesson.objects.filter(user=user, revision=revision, lesson_key__in=published)}
    submissions = LessonSubmission.objects.filter(user=user, revision=revision, lesson_key__in=published)
    checks = LessonChecklist.objects.filter(user=user, revision=revision, lesson_key__in=published)
    latest_grade = SubmissionGrade.objects.filter(submission_id=OuterRef("pk")).order_by("-id")
    graded_submissions = submissions.filter(status="submitted").annotate(
        latest_score=Subquery(latest_grade.annotate(score=F("practical")+F("defence")+F("documentation")).values("score")[:1], output_field=IntegerField()),
        latest_grade_at=Subquery(latest_grade.values("created_at")[:1]),
    )
    submitted_count = submissions.filter(status="submitted").count()
    assessed = graded_submissions.filter(latest_score__isnull=False)
    scores = assessed.aggregate(mean=Avg("latest_score"), count=Count("pk"))
    complete = sum(row.progress == "completed" for row in personal.values())
    # The denominator is published lessons, not all indexed resources or technical competence.
    percent = round(100 * complete / len(published)) if published else None
    touched = {}
    def remember(key, when):
        if key not in touched or when > touched[key]:
            touched[key] = when
    for key, row in personal.items():
        remember(key, row.updated_at)
    for key, when in submissions.values_list("lesson_key", "updated_at"):
        remember(key, when)
    for key, when in checks.values_list("lesson_key", "checked_at"):
        remember(key, when)
    resume_key = next((key for key in sorted(touched, key=lambda k: touched[k], reverse=True)
                       if not personal.get(key) or personal[key].progress != "completed"), None)
    resume = published.get(resume_key)
    if resume is None:
        resume = next((item for key, item in published.items() if key not in personal or personal[key].progress != "completed"), None)
    if gate and not gate["passed"] and not gate.get("bypass") and gate["key"] in published:
        resume = published[gate["key"]]
        resume_key = gate["key"] if gate["key"] in touched else None
    recent = list(graded_submissions.order_by("-updated_at", "-pk")[:5])
    drafts = list(submissions.filter(status="draft").order_by("-updated_at", "-pk")[:3])
    for row in drafts:
        row.resume_url = reverse("learning:lesson", args=[row.lesson_key]) + "#submission-" + row.activity_key
    recent_grades = list(assessed.order_by("-latest_grade_at", "-pk")[:5])
    resources = list(published.values())[:5]
    return {
        "foundation_gate": gate, "journey": learning_journey(user, gate, resume), "profile": profile, "display_name": (profile.full_name or user.get_full_name() or "Participant").strip(),
        "department_name": "All departments" if unrestricted_learning(user) else DEPARTMENTS.get(profile.study_path, "Unassigned study path"),
        "level_name": "All levels" if unrestricted_learning(user) else dict(User_Registration_Form.LEVELS).get(profile.level, "Not assigned"),
        "published_count": len(published), "indexed_count": len(visible),
        "completed_count": complete, "completion_percent": percent,
        "check_count": checks.count(), "bookmarked_count": sum(row.bookmarked for row in personal.values()),
        "draft_count": submissions.filter(status="draft").count(), "submitted_count": submitted_count,
        "assessed_count": scores["count"], "awaiting_count": submitted_count - scores["count"],
        "average_score": round(scores["mean"], 1) if scores["mean"] is not None else None,
        "resume": resume, "resume_existing": resume_key is not None and resume is not None,
        "recent_submissions": recent, "drafts": drafts, "recent_grades": recent_grades,
        "resources": [{"item": item, "personal": personal.get(item["key"])} for item in resources],
        "can_admin": is_administrator(user), "can_grade": is_administrator(user) or is_assessor(user),
    }
