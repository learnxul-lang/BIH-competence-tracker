from django.urls import path
from . import views, centre, activity_views, python_runtime, python_views, engineering, engineering_runtime, foundation_views, mastery_views

from . import df_professional, df_laboratories, sql_mastery, cdf_review, route_consolidation

app_name = 'learning'

from . import cdf_gateway_views, cdf_gateway_section_views, cdf_pilot_health

urlpatterns = [
    path('learning/cdf-gateway/readiness/', cdf_pilot_health.readiness, name='cdf_gateway_readiness'),
    path('learning/cdf-gateway/sections/<str:section>/', cdf_gateway_section_views.entry, name='cdf_section_entry'),
    path('learning/cdf-gateway/attempt/<uuid:attempt_id>/', cdf_gateway_section_views.attempt_view, name='cdf_section_attempt'),
    path('learning/cdf-gateway/dataset/<uuid:attempt_id>/', cdf_gateway_section_views.download, name='cdf_section_download'),
    path('learning/cdf-gateway/assessor/', cdf_gateway_section_views.queue, name='cdf_section_queue'),
    path('learning/cdf-gateway/assessor/schedule/', cdf_gateway_section_views.schedule, name='cdf_section_schedule'),
    path('learning/cdf-gateway/assessor/<uuid:attempt_id>/', cdf_gateway_section_views.review, name='cdf_section_review'),
    path('learning/cdf-gateway/', cdf_gateway_views.dashboard, name='cdf_gateway_dashboard'),
    path('learning/cdf-gateway/theory/', cdf_gateway_views.entry, name='cdf_gateway_theory'),
    path('learning/cdf-gateway/theory/<uuid:attempt_id>/', cdf_gateway_views.attempt_view, name='cdf_gateway_theory_attempt'),
    path('learning/cdf-gateway/review/', cdf_gateway_views.review_queue, name='cdf_gateway_theory_queue'),
    path('learning/cdf-gateway/review/<uuid:attempt_id>/', cdf_gateway_views.review_attempt, name='cdf_gateway_theory_review'),
    path('learning/foundation/professional/df001/sql/<slug:key>/', sql_mastery.lesson, name='sql_lesson'),
    path('learning/foundation/professional/df001/sql-labs/<slug:key>/', sql_mastery.laboratory, name='sql_lab'),
    path('learning/foundation/topics/<slug:topic>/', foundation_views.foundation_topic, name='foundation_topic'),
    path('learning/foundation/professional/review/', cdf_review.review, name='cdf_review'),
    path('learning/foundation/professional/<slug:key>/laboratories/', df_laboratories.laboratories, name='df_laboratories'),
    path('learning/foundation/professional/<slug:key>/laboratories/<slug:lab_id>/', df_laboratories.laboratories, name='df_laboratory'),
    path('learning/foundation/professional/<slug:key>/', df_professional.professional, name='df_professional'),
    path('learning/mastery-review/', mastery_views.review_content, name='mastery_review'),
    path('learning/foundation/<slug:key>/source-runtime.js', foundation_views.v22_source_runtime, name='v22_source_runtime'),
    path('learning/foundation/<slug:key>/study/history/', mastery_views.history, name='mastery_history'),
    path('learning/foundation/<slug:key>/study/', mastery_views.study, name='mastery_study'),
    path('learning/foundation-bank/', foundation_views.question_bank, name='foundation_v3_bank'),
    path('learning/foundation/', foundation_views.foundation_entry, name='foundation_v3_home'),
    path('learning/foundation/<slug:key>/', foundation_views.foundation_workspace, name='foundation_v3'),
    path('learning/foundation-v3/', route_consolidation.legacy_foundation_home),
    path('learning/foundation-v3/<slug:key>/', route_consolidation.legacy_foundation_unit),
    path("learning/engineering/", engineering.engineering_studio, name="engineering_studio"),
    path("learning/engineering/frame/", engineering_runtime.engineering_frame, name="engineering_frame"),
    path("learning/python/", python_views.studio, name="python_studio"),
    path("learning/python/frame/", python_runtime.python_frame, name="python_frame"),
    path("learning/python/configure/<slug:key>/<slug:activity_key>/", python_views.configure, name="python_configure"),
    path("learning/grading/", python_views.grading_inbox, name="grading_inbox"),
    path("learning/grading/<int:submission_id>/", python_views.grade_submission, name="grade_submission"),
    path("learning/results/<int:submission_id>/", python_views.grade_results, name="grade_results"),

    path("learning/lesson/<slug:key>/checklist/", activity_views.save_checklist, name="save_checklist"),
    path("learning/lesson/<slug:key>/submission/<slug:activity_key>/", activity_views.save_submission, name="save_submission"),
    path("learning/submissions/", activity_views.my_submissions, name="my_submissions"),
    path("learning/submissions/inbox/", activity_views.submission_inbox, name="submission_inbox"),

    path("learning/lesson/<slug:key>/", centre.lesson, name="lesson"),
    path("learning/lesson/<slug:key>/save/", centre.save_lesson, name="save_lesson"),
    path("learning/lesson/<slug:key>/video/<slug:video_id>/", centre.video_info, name="video_info"),
    path("learning/saved/", centre.saved_lessons, name="saved_lessons"),
    path("learning/reviews/", centre.reviews, name="reviews"),
    path("learning/reviews/<slug:key>/", centre.review_lesson, name="review_lesson"),
    path("learning/reviews/<slug:key>/video/<slug:video_id>/", centre.review_video_info, name="review_video_info"),
    path('learning/content_list/', views.content_view, name='content_list'),
    path('learning/task_list/', views.task_view, name='task_list'),
    path('learning/set_lab_estimate/', views.set_lab_estimate_view, name='set_lab_estimate'),
    path('learning/create_task/', views.create_task_view, name='create_task'),
    path('learning/update_progress/', views.update_progress_view, name='update_progress'),
    path('learning/add_comment/', views.add_comment_view, name='add_comment'),

]