from django.urls import path
from . import public_learning

app_name = "public_learning"
urlpatterns = [
    path("learn/", public_learning.course, name="home"),
    path("learn/python-for-data/", public_learning.course, name="course"),
    path("learn/python-for-data/<slug:module>/<slug:slug>/", public_learning.lesson, name="lesson"),
]
