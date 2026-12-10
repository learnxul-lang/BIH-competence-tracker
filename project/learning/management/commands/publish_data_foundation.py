"""Explicit, one-lesson release action. Never run on ordinary deploys."""
import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from learning.bilm import NAMES
from learning.catalog import load_catalog
from learning.forms import LessonReviewForm
from learning.models import LessonReview, PythonExercise
from learning.prerequisites import FOUNDATION_PATH, LAB_TITLES, CAPSTONE_TITLE
from learning.python_assessment import ExerciseForm
from learning.reader import render_lesson
from learning.source import lesson_markdown, SourceUnavailable
from users.services import audit

SOURCE_REVISION = "a38e075d8778f73842f261d4cfce0877743b5b22"
RIGHTS = ("BIH-authored revised course and fictional datasets; publication explicitly "
          "authorized by the repository operator on 10 December 2026. Linked external "
          "resources remain links; embedded video permission is not asserted.")

class Command(BaseCommand):
    help = "Publish the specifically approved immutable Data Foundations V2 and its public practice configurations."

    def add_arguments(self, parser):
        parser.add_argument("--confirm-approved-release", action="store_true")

    def handle(self, *args, **options):
        if not options["confirm_approved_release"]:
            raise CommandError("Explicit publication approval required.")
        revision, items = load_catalog()
        item = next(i for i in items if i["path"] == FOUNDATION_PATH)
        if item["source_revision"] != SOURCE_REVISION:
            raise CommandError("Approved source revision changed.")
        try:
            raw = lesson_markdown(item["source_revision"], item["source_path"], item["sha"], item["size"])
        except SourceUnavailable as exc:
            raise CommandError("Approved source could not be verified.") from exc
        rendered = render_lesson(raw, item, revision, {})
        tasks = {task["title"]: task["key"] for task in rendered["tasks"]}
        required = set(LAB_TITLES) | {CAPSTONE_TITLE}
        if set(tasks) != required or len(rendered["tasks"]) != len(required):
            raise CommandError("Unexpected foundation assessment structure.")
        if any('data-bilm="'+name+'"' not in rendered["html"] for name in NAMES):
            raise CommandError("Expected visual component is missing.")
        config = json.loads((Path(__file__).resolve().parents[2] / "foundation_v2_public_exercises.json").read_text(encoding="utf-8"))
        rows = config["exercises"]
        if len(rows) != len(required) or {row["heading"] for row in rows} != required:
            raise CommandError("Unexpected exercise configuration.")
        validated = []
        for row in rows:
            form = ExerciseForm({"language":row["language"], "starter":row["starter"],
                "public_tests":json.dumps(row["public_tests"]), "assessor_tests":"[]", "rubric":row["rubric"]})
            if not form.is_valid():
                raise CommandError("Invalid public exercise configuration.")
            validated.append((tasks[row["heading"]], form.cleaned_data))
        review_form = LessonReviewForm({"status":"published", "rights_basis":RIGHTS,
            "confirm_rights":"on", "quality_checked":"on", "allow_video":False})
        if not review_form.is_valid():
            raise CommandError("Publication approval validation failed.")
        scope = {"lesson_key":item["key"], "revision":revision}
        with transaction.atomic():
            review, _ = LessonReview.objects.select_for_update().get_or_create(**scope)
            if review.status == "blocked":
                raise CommandError("Foundation is withheld; resolve the review manually.")
            created = 0
            for activity_key, data in validated:
                if not PythonExercise.objects.filter(**scope, activity_key=activity_key).exists():
                    PythonExercise.objects.create(**scope, activity_key=activity_key, **data)
                    created += 1
            if review.status != "published":
                for field in ("status","rights_basis","quality_checked","allow_video"):
                    setattr(review, field, review_form.cleaned_data[field])
                # Deployment operator approval, not an impersonated web account.
                review.reviewed_by = None
                review.save()
                audit("lesson_release_published", detail=item["key"][:16]+":"+SOURCE_REVISION[:12])
            if created:
                audit("foundation_exercises_seeded", detail=item["key"][:16]+":"+str(created))
        self.stdout.write(self.style.SUCCESS(
            "Data Foundations V2 published; %s new exercise configurations; existing configurations retained." % created))
