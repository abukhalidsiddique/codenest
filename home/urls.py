from django.urls import path
from . import views
urlpatterns = [
    path('', views.home, name='home'),
	path('instructors/', views.instructors, name='instructors'),
	path('about-us/', views.about_us, name='about_us'),
	path('contact/', views.contact, name='contact'),
	path('knowledge-base/', views.knowledge_base, name='knowledge_base'),
]