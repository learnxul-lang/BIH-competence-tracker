from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name="PracticePack", fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("revision",models.CharField(max_length=64,unique=True)),
            ("source",models.CharField(max_length=200)),("content",models.JSONField()),
            ("approved",models.BooleanField(default=False)),("created_at",models.DateTimeField(auto_now_add=True))]),
        migrations.CreateModel(name="PracticeAttempt", fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("question",models.CharField(max_length=100)),("answer",models.TextField(max_length=2000)),
            ("outcome",models.CharField(choices=[("correct","Correct"),("incorrect","Incorrect"),("reviewed","Self-review")],max_length=12)),
            ("created_at",models.DateTimeField(auto_now_add=True)),
            ("pack",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to="v4learning.practicepack")),
            ("user",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to=settings.AUTH_USER_MODEL))],
            options={"indexes":[models.Index(fields=["user","pack","question","-id"],name="v4_attempt_lookup")]}),
        migrations.CreateModel(name="LabDraft", fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("laboratory",models.CharField(max_length=100)),("code",models.TextField(blank=True,max_length=16000)),
            ("completed",models.BooleanField(default=False)),("updated_at",models.DateTimeField(auto_now=True)),
            ("pack",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to="v4learning.practicepack")),
            ("user",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to=settings.AUTH_USER_MODEL))],
            options={"constraints":[models.UniqueConstraint(fields=("pack","user","laboratory"),name="v4_unique_lab_draft")]}),
        migrations.CreateModel(name="AcquisitionFlow", fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("token",models.CharField(max_length=64,unique=True)),("source",models.CharField(max_length=16)),
            ("created_at",models.DateTimeField(auto_now_add=True)),("expires_at",models.DateTimeField(db_index=True)),
            ("user",models.OneToOneField(blank=True,null=True,on_delete=django.db.models.deletion.CASCADE,to=settings.AUTH_USER_MODEL))]),
        migrations.CreateModel(name="AcquisitionEvent", fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("event",models.CharField(max_length=40)),("lesson",models.CharField(blank=True,max_length=100)),
            ("created_at",models.DateTimeField(auto_now_add=True)),
            ("flow",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name="events",to="v4learning.acquisitionflow"))],
            options={"constraints":[models.UniqueConstraint(fields=("flow","event","lesson"),name="v4_unique_flow_event")]}),
    ]
