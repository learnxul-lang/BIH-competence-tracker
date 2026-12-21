from django.urls import path
from . import public_learning, guest_foundations, ds101, ds101_competency, learning_studio, studio_views

from . import ds101_gateway_views

app_name = "public_learning"
urlpatterns = [
    path("learn/ds101/gateway/theory/", ds101_gateway_views.entry, name="ds101_gateway_theory"),
    path("learn/ds101/gateway/theory/attempt/<uuid:attempt_id>/", ds101_gateway_views.attempt_view, name="ds101_gateway_theory_attempt"),
    path("learn/ds101/gateway/theory/review/", ds101_gateway_views.review_queue, name="ds101_gateway_theory_queue"),
    path("learn/ds101/gateway/theory/review/<uuid:attempt_id>/", ds101_gateway_views.review_attempt, name="ds101_gateway_theory_review"),
    path("learn/studio/discrete-continuous-data/", learning_studio.pilot, name="studio_pilot"),
    path("learn/studio/<slug:course>/", studio_views.library, name="studio_library"),
    path("learn/studio/<slug:course>/<slug:key>/", studio_views.episode, name="studio_episode"),
    path("learn/ds101/module-06/competency/", ds101_competency.workspace, {"module":6}, name="ds101_m06_competency"),
    path("learn/ds101/module-06/competency/<slug:activity>/", ds101_competency.workspace, {"module":6}, name="ds101_m06_activity"),
    path("learn/ds101/module-05/competency/", ds101_competency.workspace, {"module":5}, name="ds101_m05_competency"),
    path("learn/ds101/module-05/competency/<slug:activity>/", ds101_competency.workspace, {"module":5}, name="ds101_m05_activity"),
    path("learn/ds101/module-04/competency/", ds101_competency.workspace, {"module":4}, name="ds101_m04_competency"),
    path("learn/ds101/module-04/competency/<slug:activity>/", ds101_competency.workspace, {"module":4}, name="ds101_m04_activity"),
    path("learn/ds101/module-03/competency/", ds101_competency.workspace, {"module":3}, name="ds101_m03_competency"),
    path("learn/ds101/module-03/competency/<slug:activity>/", ds101_competency.workspace, {"module":3}, name="ds101_m03_activity"),
    path("learn/ds101/module-02/competency/", ds101_competency.workspace, {"module": 2}, name="ds101_m02_competency"),
    path("learn/ds101/module-02/competency/<slug:activity>/", ds101_competency.workspace, {"module": 2}, name="ds101_m02_activity"),
    path("learn/ds101/competency/", ds101_competency.workspace, name="ds101_competency"),
    path("learn/ds101/competency/<slug:activity>/", ds101_competency.workspace, name="ds101_activity"),
    path("learn/ds101/", ds101.classroom, name="ds101_home"),
    path("learn/ds101/lesson/<slug:key>/", ds101.classroom, name="ds101_lesson"),
    path("learn/common-data-foundations/", guest_foundations.home, name="guest_home"),
    path("learn/common-data-foundations/lesson/<slug:key>/", guest_foundations.published_lesson, name="guest_published_lesson"),
    path("learn/common-data-foundations/topic/<slug:key>/", guest_foundations.topic, name="guest_topic"),
    path("learn/common-data-foundations/unit/<slug:key>/", guest_foundations.unit, name="guest_unit"),
    path("learn/common-data-foundations/professional/<slug:key>/", guest_foundations.professional, name="guest_professional"),
    path("learn/common-data-foundations/sql/<slug:key>/", guest_foundations.sql, name="guest_sql"),
    path("learn/", public_learning.home, name="home"),
    path("learn/python-for-data/", public_learning.course, name="course"),
    path("learn/python-for-data/<slug:module>/", public_learning.course, name="module"),
    path("learn/python-for-data/<slug:module>/<slug:slug>/", public_learning.lesson, name="lesson"),
    path("sitemap.xml", public_learning.sitemap, name="sitemap"),
    path("robots.txt", public_learning.robots, name="robots"),
]
