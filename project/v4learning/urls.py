from django.urls import path
from . import views, analytics

app_name="v4learning"
urlpatterns=[
    path("learning/v4/practice/",views.practice,name="practice"),
    path("learn/analytics/consent/",analytics.consent,name="consent"),
    path("learning/v4/analytics/",analytics.report,name="analytics"),
]
