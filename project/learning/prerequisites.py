"""Mandatory common data foundation; official assessment, not self-reported progress."""
from django.db.models import F, IntegerField, OuterRef, Subquery
from .catalog import FOUNDATION_V2, load_catalog
from .models import LessonReview, LessonSubmission, SubmissionGrade

DATA_PATHS = {"DS", "DE"}
FOUNDATION_PATH = FOUNDATION_V2["path"]
ORIENTATION = {"DATA SCIENCE/README.md", "DATA SCIENCE/Python For Data.md", FOUNDATION_PATH}
LAB_TITLES = ("Lab 01 — Participant Registration",
    "Lab 02 — Project Evaluation Engine",
    "Lab 03 — Innovation Project Scores",
    "Lab 04 — Community Participant Inspection",
    "Lab 05 — Clean the Participant Records",
    "Lab 06 — Joining Data",
    "Lab 07 — Community Insights",
    "Lab 08 — Community Performance Investigation",
    "Lab 09 — Validate the Analysis",)
CAPSTONE_TITLE = "Competence Assessment — BIH Community Data Investigation"
PASS_MARK = 65

def is_data_specialist(item):
    return item["path"].startswith("DATA SCIENCE/") and item["path"] not in ORIENTATION

def foundation_status(user, study_path):
    if study_path not in DATA_PATHS:
        return None
    revision, items = load_catalog()
    foundation = next(item for item in items if item["path"] == FOUNDATION_PATH)
    published = LessonReview.objects.filter(lesson_key=foundation["key"], revision=revision,
                                            status="published").exists()
    # Titles come only from the immutable server-discovered task headings, never from POST data.
    rows = LessonSubmission.objects.filter(user=user, lesson_key=foundation["key"],
                revision=revision, status="submitted")
    labs = set(rows.filter(activity_title__in=LAB_TITLES).values_list("activity_title", flat=True))
    latest = SubmissionGrade.objects.filter(submission_id=OuterRef("pk")).order_by("-id")
    capstone = rows.filter(activity_title=CAPSTONE_TITLE).annotate(
        official_mark=Subquery(latest.annotate(mark=F("practical")+F("defence")+F("documentation")).values("mark")[:1],
                              output_field=IntegerField())).order_by("pk").first()
    mark = capstone.official_mark if capstone else None
    passed = len(labs) == len(LAB_TITLES) and mark is not None and mark >= PASS_MARK
    return {"key":foundation["key"], "published":published, "passed":passed,
            "labs_done":len(labs), "labs_total":len(LAB_TITLES), "mark":mark,
            "capstone_submitted":capstone is not None, "pass_mark":PASS_MARK}

def locked(item, status):
    return bool(status is not None and not status["passed"] and is_data_specialist(item))

def participant_foundation(user):
    return foundation_status(user, user.user_registration_table.study_path)
