import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("learning", "0001_learning_centre"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(
            name="LessonChecklist",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("lesson_key", models.CharField(max_length=64)),
                ("revision", models.CharField(max_length=40)),
                ("activity_key", models.CharField(max_length=64)),
                ("checked_at", models.DateTimeField(auto_now_add=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="lesson_checks", to=settings.AUTH_USER_MODEL)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=("user", "lesson_key", "revision", "activity_key"), name="unique_lesson_check")]},
        ),
        migrations.CreateModel(
            name="LessonSubmission",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("lesson_key", models.CharField(max_length=64)),
                ("revision", models.CharField(max_length=40)),
                ("activity_key", models.CharField(max_length=64)),
                ("activity_title", models.CharField(max_length=200)),
                ("lesson_title", models.CharField(max_length=200)),
                ("answer", models.TextField(blank=True, max_length=16000)),
                ("evidence_url", models.URLField(blank=True, max_length=500)),
                ("status", models.CharField(choices=[("draft", "Draft"), ("submitted", "Submitted — awaiting review")], default="draft", max_length=12)),
                ("submitted_at", models.DateTimeField(blank=True, null=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="lesson_submissions", to=settings.AUTH_USER_MODEL)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=("user", "lesson_key", "revision", "activity_key"), name="unique_lesson_submission")],
                     "indexes": [models.Index(fields=["status", "-submitted_at"], name="lesson_submitted_queue_idx")]},
        ),
    ]
