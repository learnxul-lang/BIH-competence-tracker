"""Mandatory common data foundation; official assessment, not self-reported progress."""
from django.db.models import F, IntegerField, OuterRef, Subquery
from users.access import unrestricted_learning, learning_study_path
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

def legacy_foundation_status(user, study_path):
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

def archived_foundation(item):
    return item["path"] in {"DATA SCIENCE/Python For Data.md", FOUNDATION_PATH}

def foundation_status(user, study_path):
    bypass = unrestricted_learning(user)
    if study_path not in DATA_PATHS and not bypass:
        return None
    from .foundation_v3 import snapshot, LESSON_KEY
    rows = snapshot(user)
    labs = [r for r in rows if r["kind"] == "lab"]
    phases = [r for r in rows if r["kind"] == "phase"]
    capstone = rows[-1]
    mastered = sum(r["mastered"] for r in labs)
    done = sum(r["complete"] for r in labs)
    passed_phases = sum(r["complete"] for r in phases)
    legacy = legacy_foundation_status(user, study_path if study_path in DATA_PATHS else "DS")
    passed = (mastered == len(labs) and done == len(labs) and
              passed_phases == len(phases) and capstone["complete"])
    # Explicit release flag grants additional credit; existing qualifications are never revoked.
    gateway_passed = False
    from .public_learning import flag
    if flag("BIH_CDF_GATEWAY_CREDIT_ENABLED") and study_path in DATA_PATHS and not (passed or legacy["passed"]):
        from .cdf_gateway_results import official_qualification
        gateway_passed = official_qualification(user)["passed"]
    return {"key": LESSON_KEY, "published": True, "passed": bool(passed or legacy["passed"] or gateway_passed),
            "gateway_passed": gateway_passed,
            "bypass": bypass, "previous_credit": legacy["passed"], "labs_done": done, "labs_total": len(labs),
            "mastered": mastered, "phases_passed": passed_phases, "phases_total": len(phases),
            "mark": capstone["mark"], "capstone_submitted": bool(capstone["record"] and capstone["record"].status == "submitted"),
            "pass_mark": PASS_MARK}

def locked(item, status):
    return bool(status is not None and not status["passed"] and not status.get("bypass", False) and is_data_specialist(item))

def participant_foundation(user):
    return foundation_status(user, learning_study_path(user))
