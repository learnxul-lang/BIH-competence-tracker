from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("learning", "0013_cdf_gateway_sections"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name="GatewayFinalResult",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("version", models.CharField(max_length=40)),
                ("snapshot", models.JSONField()),
                ("total", models.PositiveSmallIntegerField()),
                ("competent", models.BooleanField()),
                ("moderation_note", models.TextField(max_length=4000)),
                ("approved_at", models.DateTimeField(auto_now_add=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="gateway_final_results", to=settings.AUTH_USER_MODEL)),
                ("moderator", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="gateway_moderations", to=settings.AUTH_USER_MODEL)),
                *[(name, models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, to="learning."+target)) for name, target in (
                    ("theory", "gatewaytheorygrade"), ("practical", "gatewaypracticalgrade"),
                    ("project", "gatewayprojectgrade"), ("defence", "gatewaydefencegrade"),
                    ("coding", "gatewaylivecodinggrade"),
                )],
            ],
            options={"constraints": [
                models.UniqueConstraint(fields=["user", "version"], name="gateway_final_one_result"),
                models.CheckConstraint(condition=models.Q(total__lte=100), name="gateway_final_total_max"),
                models.CheckConstraint(condition=models.Q(competent=False) | models.Q(total__gte=75), name="gateway_final_pass_total"),
            ]},
        ),
    ]
