import uuid
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("learning", "0013_cdf_gateway_sections"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name="DS201LabAttempt",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("lab_id", models.CharField(max_length=20)),
                ("version", models.CharField(max_length=12)),
                ("snapshot", models.JSONField()),
                ("code", models.TextField(blank=True, max_length=12000)),
                ("explanation", models.TextField(blank=True, max_length=8000)),
                ("evidence", models.TextField(blank=True, max_length=8000)),
                ("status", models.CharField(default="draft", max_length=12)),
                ("revision", models.PositiveIntegerField(default=0)),
                ("started_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("submitted_at", models.DateTimeField(blank=True, null=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,
                                           related_name="ds201_lab_attempts", to=settings.AUTH_USER_MODEL)),
            ],
            options={"constraints": [
                models.UniqueConstraint(fields=("user", "lab_id", "version"), name="ds201_lab_one_attempt"),
                models.CheckConstraint(condition=(models.Q(status="draft", submitted_at__isnull=True) |
                                                  models.Q(status="submitted", submitted_at__isnull=False)),
                                       name="ds201_lab_valid_state"),
            ]},
        ),
    ]
