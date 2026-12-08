from django.urls import path
from . import views

app_name = "dashboard"
urlpatterns = [
    path("dashboard/participant/", views.participant_view, name="participant"),
    path("dashboard/admin_dashboard/", views.admin_view, name="admin_dashboard"),
    path("dashboard/participants/<int:profile_id>/", views.admin_participant_detail_view, name="admin_participant_detail"),
    path("dashboard/participants/<int:profile_id>/approval/", views.approve_participant_view, name="approve_participant"),
    path("dashboard/assessor/", views.assessor_view, name="assessor"),
    path("dashboard/accounts/", views.accounts_view, name="accounts"),
    path("dashboard/accounts/<int:user_id>/role/", views.role_view, name="role"),
    path("dashboard/accounts/<int:user_id>/active/", views.account_active_view, name="account_active"),
    path("dashboard/audit/", views.audit_view, name="audit"),
]
