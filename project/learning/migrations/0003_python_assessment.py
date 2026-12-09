import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("learning", "0002_lesson_activities"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name="PythonExercise", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("lesson_key", models.CharField(max_length=64)), ("revision", models.CharField(max_length=40)), ("activity_key", models.CharField(max_length=64)),
            ("starter", models.TextField(blank=True, max_length=16000)), ("public_tests", models.JSONField(default=list)), ("assessor_tests", models.JSONField(default=list)),
            ("rubric", models.TextField(max_length=4000)), ("created_at", models.DateTimeField(auto_now_add=True)),
            ("created_by", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
        ], options={"indexes": [models.Index(fields=["lesson_key", "revision", "activity_key", "-id"], name="python_exercise_lookup")]}),
        migrations.AddField(model_name="lessonsubmission", name="python_exercise", field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="submissions", to="learning.pythonexercise")),
        migrations.AddField(model_name="lessonsubmission", name="practice_report", field=models.TextField(blank=True, max_length=4000)),
        migrations.CreateModel(name="SubmissionGrade", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("practical", models.PositiveSmallIntegerField()), ("defence", models.PositiveSmallIntegerField()), ("documentation", models.PositiveSmallIntegerField()),
            ("feedback", models.TextField(max_length=4000)), ("test_evidence", models.TextField(blank=True, max_length=4000)), ("created_at", models.DateTimeField(auto_now_add=True)),
            ("exercise", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to="learning.pythonexercise")),
            ("grader", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ("submission", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="grades", to="learning.lessonsubmission")),
        ], options={"ordering": ["-id"], "constraints": [models.CheckConstraint(condition=models.Q(practical__lte=60, defence__lte=30, documentation__lte=10), name="valid_submission_grade")]}),
    ]
