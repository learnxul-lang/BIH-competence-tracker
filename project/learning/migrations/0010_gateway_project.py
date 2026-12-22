import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("learning", "0009_gateway_practical"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(name="GatewayProjectAttempt", fields=[
            ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
            ("version", models.CharField(max_length=40)),
            ("rubric", models.JSONField()),
            ("answers", models.JSONField(default=dict)),
            ("started_at", models.DateTimeField()),
            ("deadline", models.DateTimeField()),
            ("submitted_at", models.DateTimeField(blank=True, null=True)),
            ("status", models.CharField(default="open", max_length=12)),
            ("revision", models.PositiveIntegerField(default=0)),
            ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="gateway_project_attempts", to=settings.AUTH_USER_MODEL)),
        ], options={"constraints": [
            models.UniqueConstraint(fields=("user", "version"), name="gateway_project_one_attempt"),
            models.CheckConstraint(condition=models.Q(deadline__gt=models.F("started_at")), name="gateway_project_valid_deadline"),
            models.CheckConstraint(condition=(models.Q(status="open", submitted_at__isnull=True) |
                models.Q(status__in=["submitted", "expired"], submitted_at__isnull=False)), name="gateway_project_valid_state"),
        ]}),
        migrations.CreateModel(name="GatewayProjectDataset", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("generator_version", models.CharField(max_length=40)),
            ("learner_archive", models.BinaryField(editable=False)),
            ("archive_sha256", models.CharField(max_length=64)),
            ("reviewer_evidence", models.JSONField()),
            ("novel_archive", models.BinaryField(editable=False)),
            ("novel_sha256", models.CharField(max_length=64)),
            ("novel_evidence", models.JSONField()),
            ("attempt", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="dataset", to="learning.gatewayprojectattempt")),
        ]),
        migrations.CreateModel(name="GatewayProjectGrade", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("marks", models.JSONField()),
            ("verification", models.JSONField()),
            ("total", models.PositiveSmallIntegerField()),
            ("repository_verified", models.BooleanField(default=False)),
            ("feedback", models.TextField(max_length=4000)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("attempt", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="official_grade", to="learning.gatewayprojectattempt")),
            ("reviewer", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
        ], options={"constraints": [
            models.CheckConstraint(condition=models.Q(total__lte=40), name="gateway_project_grade_max"),
            models.CheckConstraint(condition=models.Q(repository_verified=True) | models.Q(total=0), name="gateway_project_verified_marks"),
        ]}),
    ]
