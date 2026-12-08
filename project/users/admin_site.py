from django.contrib.admin import AdminSite
from django.shortcuts import redirect


class SuperuserAdminSite(AdminSite):
    """Generic admin is read-only and reserved for infrastructure superusers."""
    def has_permission(self, request):
        return request.user.is_active and request.user.is_superuser

    def login(self, request, extra_context=None):
        # Use the audited, throttled BIH login even for Django admin.
        return redirect("users:login")

    def logout(self, request, extra_context=None):
        from .views import logout_view
        return logout_view(request)
