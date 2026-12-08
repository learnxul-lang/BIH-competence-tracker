from django.urls import path
from . import views, centre

app_name = 'learning'

urlpatterns = [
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