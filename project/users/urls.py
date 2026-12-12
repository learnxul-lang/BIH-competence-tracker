from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

app_name = "users"
urlpatterns = [
    path("", views.home, name="home"),
    path("login/", views.login_view, name="login"),
    path("register/", views.register_view, name="register"),
    path("logout/", views.logout_view, name="logout"),
    path("workspace/", views.workspace, name="workspace"),
    path("workspace/switch/", views.switch_workspace, name="switch_workspace"),
    path("password-reset/", views.RecoveryRequestView.as_view(), name="password_reset"),
    path("password-reset/done/", auth_views.PasswordResetDoneView.as_view(template_name="recovery_done.html"), name="password_reset_done"),
    path("password-reset/<uidb64>/<token>/", views.RecoveryConfirmView.as_view(), name="password_reset_confirm"),
    path("password-reset/complete/", auth_views.PasswordResetCompleteView.as_view(template_name="recovery_complete.html"), name="password_reset_complete"),
]
