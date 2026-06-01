from django.contrib import admin
from .models import User, InstructorCertificate, InstructorExperience, InstructorEducation, StudentCertificate

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ['email', 'name', 'username', 'role', 'is_staff']
    list_filter = ['role', 'is_staff', 'created_at']
    search_fields = ['email', 'name', 'username']


@admin.register(InstructorCertificate)
class InstructorCertificateAdmin(admin.ModelAdmin):
    list_display = ['title', 'instructor', 'issuing_organization', 'issue_date']
    list_filter = ['issue_date']
    search_fields = ['title', 'instructor__name', 'issuing_organization']


@admin.register(InstructorExperience)
class InstructorExperienceAdmin(admin.ModelAdmin):
    list_display = ['job_title', 'instructor', 'company', 'start_date', 'current']
    list_filter = ['employment_type', 'current', 'start_date']
    search_fields = ['job_title', 'instructor__name', 'company']


@admin.register(InstructorEducation)
class InstructorEducationAdmin(admin.ModelAdmin):
    list_display = ['degree', 'instructor', 'school', 'field_of_study', 'end_date']
    list_filter = ['end_date']
    search_fields = ['degree', 'instructor__name', 'school', 'field_of_study']


@admin.register(StudentCertificate)
class StudentCertificateAdmin(admin.ModelAdmin):
    list_display = ['certificate_id', 'student', 'course', 'issued_at', 'month', 'year']
    list_filter = ['issued_at', 'year', 'month']
    search_fields = ['certificate_id', 'student__name', 'student__email', 'course__title']
    