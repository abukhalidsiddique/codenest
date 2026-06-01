from collections import defaultdict

from django.shortcuts import render
from django.contrib.auth import get_user_model
from course.models import Category, Course
from enrollment.models import Enrollment

User = get_user_model()


def home(request):
    students = User.objects.filter(role='student').count()
    courses = Course.objects.filter(is_published=True).count()
    categories = Category.objects.all()
    featured_courses = Course.objects.filter(is_published=True)[:6]
    context = {
        'featured_courses': featured_courses,
        'students': students,
        'courses': courses,
        'categories': categories,
    }
    return render(request, 'home/index.html', context)


def course_index(request):
	return render(request, 'course/index.html')


def about_us(request):
    instructors_qs = User.objects.filter(role='instructor').prefetch_related('courses')
    instructors = list(instructors_qs)
    context = {
        'instructors': instructors,
    }
    return render(request, 'home/about.html', {'instructors': instructors})


def contact(request):
	return render(request, 'home/contact.html')


def knowledge_base(request):
	return render(request, 'home/knowledge-base.html')


def instructors(request):
    instructors_qs = User.objects.filter(role='instructor').prefetch_related('courses')
    instructors = list(instructors_qs)
    context = {
        'instructors': instructors,
    }
    return render(request, 'home/instructors.html', context)

