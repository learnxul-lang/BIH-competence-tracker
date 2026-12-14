from django.urls import path
from . import views, analytics

app_name="v4learning"
urlpatterns=[
    path("learning/v4/practice/",views.practice,name="practice"),
    path("learning/v4/datasets/",views.dataset_workspace,name="dataset"),
    path("learning/v4/datasets/retail.csv",views.dataset_csv,name="dataset_csv"),
    path("learn/analytics/consent/",analytics.consent,name="consent"),
    path("learning/v4/analytics/",analytics.report,name="analytics"),
]
