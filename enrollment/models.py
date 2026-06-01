from django.db import models
from django.conf import settings
from course.models import Course
import uuid
import calendar
from datetime import datetime

User = settings.AUTH_USER_MODEL

class batch(models.Model):
    start = models.DateTimeField(null=True,blank=True)
    deadline = models.DateTimeField(null=True,blank=True)
    orientation = models.DateTimeField(null=True,blank=True)
    duration = models.IntegerField(null=True,blank=True,help_text="in months")
    students = models.PositiveIntegerField(default=0)
    name = models.CharField(max_length=50)
    certified = models.IntegerField(null=True,blank=True)
    instructor = models.ManyToManyField(User,related_name="batch")
    course = models.ForeignKey(Course,on_delete=models.SET_NULL,null=True,blank=True,related_name="batch")


class Enrollment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='enrollments')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='enrollments')

    progress = models.FloatField(default=0)
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'course')
    
    def update_progress(self):
        """Calculate and update progress based on completed lessons"""
        from dash.models import LessonProgress
        total_lessons = self.course.get_total_lessons()
        if total_lessons == 0:
            self.progress = 0
        else:
            completed = LessonProgress.objects.filter(
                user=self.user,
                course=self.course,
                is_completed=True
            ).count()
            self.progress = (completed / total_lessons) * 100
            
            # Check for course completion
            was_completed = self.is_completed
            if self.progress >= 100 and not was_completed:
                self.is_completed = True
                from django.utils import timezone
                self.completed_at = timezone.now()
                self.save()
                # Generate certificate
                self.generate_certificate()
            elif not was_completed:
                self.is_completed = False
                self.completed_at = None
                self.save()
        
        self.save()
        return self.progress
    
    def generate_certificate(self):
        """Generate certificate for course completion"""
        from accounts.models import StudentCertificate
        from dash.models import LessonProgress
        now = self.completed_at or timezone.now()
        month_name = calendar.month_name[now.month]
        year = now.year
        
        # Get lesson counts
        total_lessons = self.course.get_total_lessons()
        completed_lessons = LessonProgress.objects.filter(
            user=self.user,
            course=self.course,
            is_completed=True
        ).count()
        
        # Generate unique certificate ID
        cert_id = f"CN-{self.user.id.hex[:8].upper()}-{self.course.id.hex[:6].upper()}-{year}"
        
        StudentCertificate.objects.get_or_create(
            student=self.user,
            course=self.course,
            defaults={
                'certificate_id': cert_id,
                'month': month_name,
                'year': year,
                'total_lessons': total_lessons,
                'completed_lessons': completed_lessons,
            }
        )
