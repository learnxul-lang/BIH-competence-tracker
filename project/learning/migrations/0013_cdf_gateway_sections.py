import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [("learning", "0012_cdf_gateway_theory"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name="CDFGatewaySectionAttempt", fields=[
            ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
            ("version", models.CharField(max_length=40)),
            ("section", models.CharField(max_length=1)),
            ("issued", models.JSONField(default=dict)),
            ("private_control", models.JSONField(default=dict)),
            ("answers", models.JSONField(default=dict)),
            ("status", models.CharField(default="open", max_length=12)),
            ("revision", models.PositiveIntegerField(default=0)),
            ("started_at", models.DateTimeField(blank=True, null=True)),
            ("deadline", models.DateTimeField(blank=True, null=True)),
            ("submitted_at", models.DateTimeField(blank=True, null=True)),
            ("scheduled_at", models.DateTimeField(blank=True, null=True)),
            ("released_at", models.DateTimeField(blank=True, null=True)),
            ("oral_evidence", models.TextField(blank=True, max_length=4000)),
            ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="cdf_section_attempts", to=settings.AUTH_USER_MODEL)),
            ("supervisor", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="cdf_supervised_attempts", to=settings.AUTH_USER_MODEL)),
        ], options={"constraints": [
            models.UniqueConstraint(fields=("user","version","section"), name="cdf_section_one_attempt"),
            models.CheckConstraint(condition=models.Q(section__in=["B","C","D"]), name="cdf_section_valid_key"),
            models.CheckConstraint(condition=models.Q(status="scheduled", started_at__isnull=True, deadline__isnull=True, submitted_at__isnull=True, section="D") | (models.Q(started_at__isnull=False, deadline__gt=models.F("started_at")) & (models.Q(status="open", submitted_at__isnull=True) | models.Q(status__in=["submitted","expired"], submitted_at__isnull=False))), name="cdf_section_valid_state"),
            models.CheckConstraint(condition=models.Q(section="D", supervisor__isnull=False, scheduled_at__isnull=False) | models.Q(section__in=["B","C"], supervisor__isnull=True, scheduled_at__isnull=True, released_at__isnull=True), name="cdf_section_supervision"),
        ]}),
        migrations.CreateModel(name="CDFGatewaySectionGrade", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("marks", models.JSONField()),
            ("verification", models.JSONField()),
            ("total", models.PositiveSmallIntegerField()),
            ("feedback", models.TextField(max_length=4000)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("attempt", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="official_grade", to="learning.cdfgatewaysectionattempt")),
            ("reviewer", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="cdf_section_reviews", to=settings.AUTH_USER_MODEL)),
        ], options={"constraints":[models.CheckConstraint(condition=models.Q(total__lte=35), name="cdf_section_grade_max")]}),
    ]
