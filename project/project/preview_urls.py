from django.urls import include, path
from . import preview_views as v

users = [
    path("", v.home, name="home"), path("login/", v.login, name="login"),
    path("register/", v.register, name="register"), path("workspace/", v.workspace, name="workspace"),
    path("password-reset/", v.recovery, name="password_reset"), path("logout/", v.unavailable, name="logout"),
]
dashboard = [
    path("dashboard/participant/", v.participant, name="participant"),
    path("dashboard/admin_dashboard/", v.administrator, name="admin_dashboard"),
    path("dashboard/participants/<int:profile_id>/", v.detail, name="admin_participant_detail"),
    path("dashboard/participants/<int:profile_id>/approval/", v.unavailable, name="approve_participant"),
    path("dashboard/assessor/", v.assessor, name="assessor"),
    path("dashboard/accounts/", v.accounts, name="accounts"),
    path("dashboard/accounts/<int:user_id>/role/", v.unavailable, name="role"),
    path("dashboard/accounts/<int:user_id>/active/", v.unavailable, name="account_active"),
    path("dashboard/audit/", v.audit, name="audit"),
]
learning = [
    path("learning/content_list/", v.unavailable, name="content_list"),
    path("learning/task_list/", v.unavailable, name="task_list"),
    path("learning/create_task/", v.unavailable, name="create_task"),
]
urlpatterns = [
    path("", include((users, "users"))),
    path("", include((dashboard, "dashboard"))),
    path("", include((learning, "learning"))),
    path("preview/dashboard/", v.participant),
    path("preview/approval/", v.approval),
]
