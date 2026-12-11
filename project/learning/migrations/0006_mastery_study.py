from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("learning", "0005_foundation_v3"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name="MasteryStudyRecord", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("version", models.CharField(max_length=40)),
            ("unit", models.CharField(max_length=16)),
            ("responses", models.JSONField(default=dict)),
            ("last_question", models.CharField(blank=True, max_length=40)),
            ("challenge_code", models.TextField(blank=True, max_length=16000)),
            ("reflection", models.TextField(blank=True, max_length=2000)),
            ("feedback", models.TextField(blank=True, max_length=1000)),
            ("updated_at", models.DateTimeField(auto_now=True)),
            ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
        ], options={"constraints": [models.UniqueConstraint(fields=("user", "version", "unit"), name="unique_mastery_study_unit")]}),
        migrations.CreateModel(name="MasteryContentReview", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("version", models.CharField(max_length=40)),
            ("unit", models.CharField(max_length=16)),
            ("approved", models.BooleanField(default=False)),
            ("video_segments", models.JSONField(default=dict, blank=True)),
            ("notes", models.TextField(blank=True, max_length=2000)),
            ("reviewed_at", models.DateTimeField(auto_now=True)),
            ("reviewed_by", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
        ], options={"constraints": [models.UniqueConstraint(fields=("version", "unit"), name="unique_mastery_content_review")]}),
    ]
