from django.urls import include, path
from . import preview_views as views

# Explicit allowlist: real login, registration, admin and learning views are never mounted.
user_routes = [
    path("", views.home, name="home"),
    path("login/", views.login_preview, name="login"),
    path("register/", views.register_preview, name="register"),
]
urlpatterns = [
    path("", include((user_routes, "users"))),
    path("preview/dashboard/", views.dashboard, name="preview_dashboard"),
    path("preview/approval/", views.approval, name="preview_approval"),
]
