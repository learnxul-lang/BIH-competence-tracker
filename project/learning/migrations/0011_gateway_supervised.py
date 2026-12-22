import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("learning", "0010_gateway_project"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(name="GatewaySupervisedSession", fields=[
            ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
            ("version", models.CharField(max_length=40)),
            ("scheduled_at", models.DateTimeField()),
            ("meeting_url", models.CharField(blank=True,max_length=180)),
            ("phase", models.CharField(default="scheduled",max_length=16)),
            ("defence_questions", models.JSONField()),
            ("challenge", models.JSONField()),
            ("private_control", models.JSONField()),
            ("defence_started_at", models.DateTimeField(blank=True,null=True)),
            ("defence_deadline", models.DateTimeField(blank=True,null=True)),
            ("coding_started_at", models.DateTimeField(blank=True,null=True)),
            ("coding_deadline", models.DateTimeField(blank=True,null=True)),
            ("coding_submitted_at", models.DateTimeField(blank=True,null=True)),
            ("coding_answers", models.JSONField(default=dict)),
            ("revision", models.PositiveIntegerField(default=0)),
            ("schedule_history", models.JSONField(default=list)),
            ("project", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT,related_name="supervised_session",to="learning.gatewayprojectattempt")),
            ("assessor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="gateway_supervised_assignments",to=settings.AUTH_USER_MODEL)),
            ("scheduled_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="gateway_supervised_schedules",to=settings.AUTH_USER_MODEL)),
        ],options={"constraints":[
            models.CheckConstraint(condition=models.Q(phase__in=["scheduled","defence","defence_done","coding","coding_done"]),name="gateway_supervised_valid_phase"),
            models.CheckConstraint(condition=models.Q(defence_deadline__isnull=True)|models.Q(defence_deadline__gt=models.F("defence_started_at")),name="gateway_supervised_d_deadline"),
            models.CheckConstraint(condition=models.Q(coding_deadline__isnull=True)|models.Q(coding_deadline__gt=models.F("coding_started_at")),name="gateway_supervised_e_deadline"),
        ]}),
        *[
            migrations.CreateModel(name=name,fields=[
                ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
                ("marks",models.JSONField()),
                ("verification",models.JSONField()),
                ("total",models.PositiveSmallIntegerField()),
                ("feedback",models.TextField(max_length=4000)),
                ("created_at",models.DateTimeField(auto_now_add=True)),
                ("session",models.OneToOneField(on_delete=django.db.models.deletion.PROTECT,related_name=relation,to="learning.gatewaysupervisedsession")),
                ("reviewer",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name=reviews,to=settings.AUTH_USER_MODEL)),
            ],options={"constraints":[models.CheckConstraint(condition=models.Q(total__lte=maximum),name=constraint)]})
            for name,relation,reviews,maximum,constraint in (
                ("GatewayDefenceGrade","defence_grade","gateway_defence_reviews",15,"gateway_defence_grade_max"),
                ("GatewayLiveCodingGrade","coding_grade","gateway_coding_reviews",10,"gateway_coding_grade_max"),
            )
        ],
    ]
