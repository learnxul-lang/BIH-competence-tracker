import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("learning", "0011_gateway_supervised"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(name="CDFGatewayTheoryAttempt", fields=[
            ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
            ("version", models.CharField(max_length=40)),
            ("questions", models.JSONField()),
            ("reviewer_rubric", models.JSONField()),
            ("answers", models.JSONField(default=dict)),
            ("started_at", models.DateTimeField()),
            ("deadline", models.DateTimeField()),
            ("submitted_at", models.DateTimeField(blank=True, null=True)),
            ("status", models.CharField(default="open", max_length=12)),
            ("revision", models.PositiveIntegerField(default=0)),
            ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="cdf_theory_attempts", to=settings.AUTH_USER_MODEL)),
        ], options={"constraints": [
            models.UniqueConstraint(fields=("user", "version"), name="cdf_gateway_theory_one_attempt"),
            models.CheckConstraint(condition=models.Q(deadline__gt=models.F("started_at")), name="cdf_gateway_theory_valid_deadline"),
            models.CheckConstraint(condition=(models.Q(status="open", submitted_at__isnull=True) |
                models.Q(status__in=["submitted", "expired"], submitted_at__isnull=False)), name="cdf_gateway_theory_valid_state"),
        ]}),
        migrations.CreateModel(name="CDFGatewayTheoryGrade", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("marks", models.JSONField()),
            ("total", models.PositiveSmallIntegerField()),
            ("feedback", models.TextField(max_length=4000)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("attempt", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="official_grade", to="learning.cdfgatewaytheoryattempt")),
            ("reviewer", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
        ], options={"constraints": [
            models.CheckConstraint(condition=models.Q(total__lte=20), name="cdf_gateway_theory_grade_max"),
        ]}),
    ]
