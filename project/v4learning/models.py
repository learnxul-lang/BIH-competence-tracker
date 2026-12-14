"""Additive V4 formative data, deliberately separate from official assessment."""
from django.conf import settings
from django.db import models


class PracticePack(models.Model):
    revision = models.CharField(max_length=64, unique=True)
    source = models.CharField(max_length=200)
    content = models.JSONField()
    approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)


class PracticeAttempt(models.Model):
    pack = models.ForeignKey(PracticePack, on_delete=models.PROTECT)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    question = models.CharField(max_length=100)
    answer = models.TextField(max_length=2000)
    outcome = models.CharField(max_length=12, choices=[("correct","Correct"),("incorrect","Incorrect"),("reviewed","Self-review")])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["user","pack","question","-id"], name="v4_attempt_lookup")]


class LabDraft(models.Model):
    pack = models.ForeignKey(PracticePack, on_delete=models.PROTECT)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    laboratory = models.CharField(max_length=100)
    code = models.TextField(max_length=16000, blank=True)
    completed = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["pack","user","laboratory"], name="v4_unique_lab_draft")]


class AcquisitionFlow(models.Model):
    token = models.CharField(max_length=64, unique=True)
    source = models.CharField(max_length=16)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(db_index=True)


class AcquisitionEvent(models.Model):
    flow = models.ForeignKey(AcquisitionFlow, on_delete=models.CASCADE, related_name="events")
    event = models.CharField(max_length=40)
    lesson = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["flow","event","lesson"], name="v4_unique_flow_event")]
