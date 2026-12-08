from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from .models import AuthAuditEvent, RoleGrant, User_Registration_Table

# Account state and role changes go through the audited BIH workspace.
for model in (get_user_model(), Group):
    if admin.site.is_registered(model):
        admin.site.unregister(model)


class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(User_Registration_Table)
class ProfileAdmin(ReadOnlyAdmin):
    list_display = ("user", "study_path", "active_status")
    list_filter = ("active_status",)


@admin.register(RoleGrant)
class RoleAdmin(ReadOnlyAdmin):
    list_display = ("user", "role", "granted_at")


@admin.register(AuthAuditEvent)
class AuditAdmin(ReadOnlyAdmin):
    list_display = ("action", "actor", "subject", "detail", "created_at")
    list_filter = ("action",)
