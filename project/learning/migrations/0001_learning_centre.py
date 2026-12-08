import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(
            name="LessonReview",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("lesson_key", models.CharField(max_length=64)),
                ("revision", models.CharField(max_length=40)),
                ("status", models.CharField(choices=[("pending", "Pending review"), ("published", "Published in learning centre"), ("link_only", "Original source link only"), ("blocked", "Withheld")], default="pending", max_length=12)),
                ("rights_basis", models.TextField(blank=True, max_length=2000)),
                ("quality_checked", models.BooleanField(default=False)),
                ("allow_video", models.BooleanField(default=False)),
                ("reviewed_at", models.DateTimeField(auto_now=True)),
                ("reviewed_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="lesson_reviews", to=settings.AUTH_USER_MODEL)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=("lesson_key", "revision"), name="unique_lesson_review_version")]},
        ),
        migrations.CreateModel(
            name="PersonalLesson",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("lesson_key", models.CharField(max_length=64)),
                ("revision", models.CharField(max_length=40)),
                ("bookmarked", models.BooleanField(default=False)),
                ("notes", models.TextField(blank=True, max_length=4000)),
                ("progress", models.CharField(choices=[("not_started", "Not started"), ("in_progress", "In progress"), ("completed", "Self-reported complete")], default="not_started", max_length=16)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="personal_lessons", to=settings.AUTH_USER_MODEL)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=("user", "lesson_key", "revision"), name="unique_personal_lesson_version")]},
        ),
    ]
