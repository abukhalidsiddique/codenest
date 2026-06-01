from django.urls import path
from . import views

urlpatterns = [
    path('', views.course_list, name='course_index'),
    path('<uuid:course_id>/', views.course_detail, name='course_detail'),
    
    # Comment and notification endpoints
    path('lesson/<uuid:lesson_id>/comments/', views.get_lesson_comments, name='get_lesson_comments'),
    path('lesson/<uuid:lesson_id>/mentions/', views.lesson_mention_users, name='lesson_mention_users'),
    path('lesson/<uuid:lesson_id>/comment/add/', views.add_lesson_comment, name='add_lesson_comment'),
    path('comment/<uuid:comment_id>/reply/', views.reply_to_comment, name='reply_to_comment'),
    path('notifications/', views.get_student_notifications, name='get_student_notifications'),
    path('notifications/<uuid:notification_id>/read/', views.mark_notification_read, name='mark_notification_read'),
    path('<uuid:course_id>/notice/add/', views.post_course_notice, name='post_course_notice'),
]
