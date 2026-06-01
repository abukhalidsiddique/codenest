from django.contrib import admin
from .models import Enrollment, batch

@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ['user', 'course', 'progress', 'enrolled_at']
    list_filter = ['enrolled_at']
    search_fields = ['user__email', 'course__title']
@admin.register(batch)
class batchAdmin(admin.ModelAdmin):
    list_display = ['name', 'course', 'start', 'deadline', 'duration']
    list_filter = ['course', 'start', 'deadline', 'duration']
    search_fields = ['name', 'course__title']