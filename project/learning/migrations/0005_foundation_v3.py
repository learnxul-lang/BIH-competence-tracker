from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [("learning","0004_engineering_language"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name="FoundationUnitProgress", fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("version",models.CharField(max_length=40)),("unit",models.CharField(max_length=16)),
            ("learned",models.BooleanField(default=False)),("demonstrated",models.BooleanField(default=False)),
            ("last_stage",models.CharField(default="learn",max_length=16)),("updated_at",models.DateTimeField(auto_now=True)),
            ("user",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to=settings.AUTH_USER_MODEL)),
        ],options={"constraints":[models.UniqueConstraint(fields=("user","version","unit"),name="unique_foundation_v3_unit")]}),
        migrations.CreateModel(name="FoundationPracticeAttempt",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("version",models.CharField(max_length=40)),("unit",models.CharField(max_length=16)),
            ("answers",models.JSONField(default=dict)),("correct",models.PositiveSmallIntegerField()),
            ("total",models.PositiveSmallIntegerField()),("created_at",models.DateTimeField(auto_now_add=True)),
            ("user",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to=settings.AUTH_USER_MODEL)),
        ],options={"ordering":["-id"],"indexes":[models.Index(fields=["user","version","unit","-id"],name="foundation_v3_attempt_idx")]}),
    ]
