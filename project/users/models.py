from django.conf import settings
from django.db import models
from django.utils import timezone


class User_Registration_Table(models.Model):
    STATUS = [
        ("pending", "Pending Approval"), ("approved", "Approved"),
        ("rejected", "Rejected"), ("suspended", "Account Suspended"),
    ]
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    cellphone = models.CharField(null=True)
    study_path = models.CharField(null=True)
    level = models.CharField(null=True)
    github_url = models.URLField()
    full_name = models.CharField(null=True)
    active_status = models.CharField(default="pending", choices=STATUS, max_length=16)

    def __str__(self):
        return self.full_name or self.user.get_username()


class RoleGrant(models.Model):
    class Role(models.TextChoices):
        ADMINISTRATOR = "administrator", "Administrator"
        ASSESSOR = "assessor", "Assessor"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bih_roles")
    role = models.CharField(max_length=16, choices=Role.choices)
    granted_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "role"], name="unique_bih_role"),
            models.CheckConstraint(condition=models.Q(role__in=["administrator", "assessor"]), name="valid_bih_role"),
        ]


class AuthAuditEvent(models.Model):
    action = models.CharField(max_length=40, db_index=True)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                              on_delete=models.SET_NULL, related_name="bih_audit_actions")
    subject = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                on_delete=models.SET_NULL, related_name="bih_audit_subjects")
    detail = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-pk"]


class AuthThrottle(models.Model):
    key = models.CharField(max_length=64, unique=True)
    count = models.PositiveIntegerField(default=0)
    expires_at = models.DateTimeField(db_index=True)
