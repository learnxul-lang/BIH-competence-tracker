from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("users.urls")),
    path("", include("learning.public_urls")),
    path("", include("v4learning.urls")),
    path("", include("learning.urls")),
    path("", include("dashboard.urls")),
]
