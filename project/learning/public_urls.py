from django.urls import path
from . import public_learning

app_name = "public_learning"
urlpatterns = [
    path("learn/", public_learning.home, name="home"),
    path("learn/python-for-data/", public_learning.course, name="course"),
    path("learn/python-for-data/<slug:module>/", public_learning.course, name="module"),
    path("learn/python-for-data/<slug:module>/<slug:slug>/", public_learning.lesson, name="lesson"),
    path("sitemap.xml", public_learning.sitemap, name="sitemap"),
    path("robots.txt", public_learning.robots, name="robots"),
]
