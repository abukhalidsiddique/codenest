from django.urls import path
from . import views
from . import password_views

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('verify/<str:token>/', views.verify_email, name='verify_email'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
    path('instructor/<uuid:instructor_id>/', views.instructor_detail, name='instructor_detail'),
    path('password-reset/', password_views.password_reset_request, name='password_reset'),
    path('password-reset/<str:token>/', password_views.password_reset_confirm, name='password_reset_confirm'),
    
    # Instructor Profile Management
    path('instructor-profile/edit/', views.instructor_profile_edit, name='instructor_profile_edit'),
    
    # Certificate Management
    path('instructor-profile/certificate/add/', views.add_certificate, name='add_certificate'),
    path('instructor-profile/certificate/<int:certificate_id>/edit/', views.edit_certificate, name='edit_certificate'),
    path('instructor-profile/certificate/<int:certificate_id>/delete/', views.delete_certificate, name='delete_certificate'),
    
    # Experience Management
    path('instructor-profile/experience/add/', views.add_experience, name='add_experience'),
    path('instructor-profile/experience/<int:experience_id>/edit/', views.edit_experience, name='edit_experience'),
    path('instructor-profile/experience/<int:experience_id>/delete/', views.delete_experience, name='delete_experience'),
    
    # Education Management
    path('instructor-profile/education/add/', views.add_education, name='add_education'),
    path('instructor-profile/education/<int:education_id>/edit/', views.edit_education, name='edit_education'),
    path('instructor-profile/education/<int:education_id>/delete/', views.delete_education, name='delete_education'),
    
    # Student Certificate Download
    path('certificate/<uuid:certificate_id>/download/', views.download_certificate, name='download_certificate'),
    path('certificate/<uuid:certificate_id>/view/', views.view_certificate, name='view_certificate'),
]