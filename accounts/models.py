from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
import uuid
import secrets

class UserManager(BaseUserManager):
    def create_user(self,email,password=None,**extra_fields):
        if not email:
            raise ValueError("Email Required")
        email = self.normalize_email(email)
        user = self.model(email=email,**extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('email_verified', True)
        return self.create_user(email, password, **extra_fields)
    
class User(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    username = models.CharField(max_length=50, unique=True)
    profile_image = models.ImageField(upload_to='users/', null=True, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    role = models.CharField(
        max_length=20,
        choices=[
            ('viewer', 'Viewer'),
            ('student', 'Student'),
            ('instructor', 'Instructor'),
            ('admin', 'Admin'),
        ],
        default='viewer'
    )

    is_active = models.BooleanField(default=False)
    is_staff = models.BooleanField(default=False)
    email_verified = models.BooleanField(default=False)
    email_verification_token = models.CharField(max_length=255, blank=True, null=True)
    password_reset_token = models.CharField(max_length=255, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    def generate_verification_token(self):
        self.email_verification_token = secrets.token_urlsafe(32)
        return self.email_verification_token

    def __str__(self):
        return self.email

    @property
    def student_count(self):
        """
        Returns the number of unique students enrolled in courses taught by this instructor.
        Raises AttributeError if the user is not an instructor.
        """
        if getattr(self, 'role', None) != 'instructor':
            raise AttributeError("student_count is only available for instructors.")
        from enrollment.models import Enrollment
        return Enrollment.objects.filter(course__instructor=self).values('user').distinct().count()


class InstructorCertificate(models.Model):
    instructor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='certificates')
    title = models.CharField(max_length=255)
    issuing_organization = models.CharField(max_length=255)
    issue_date = models.DateField()
    expiration_date = models.DateField(null=True, blank=True)
    credential_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-issue_date']
    
    def __str__(self):
        return f"{self.title} - {self.instructor.name}"


class InstructorExperience(models.Model):
    instructor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='experiences')
    job_title = models.CharField(max_length=255)
    company = models.CharField(max_length=255)
    employment_type = models.CharField(
        max_length=50,
        choices=[
            ('full-time', 'Full Time'),
            ('part-time', 'Part Time'),
            ('self-employed', 'Self Employed'),
            ('freelance', 'Freelance'),
            ('contract', 'Contract'),
        ],
        default='full-time'
    )
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    current = models.BooleanField(default=False)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-start_date']
    
    def __str__(self):
        return f"{self.job_title} at {self.company} - {self.instructor.name}"


class InstructorEducation(models.Model):
    instructor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='educations')
    school = models.CharField(max_length=255)
    degree = models.CharField(max_length=255)
    field_of_study = models.CharField(max_length=255)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    grade = models.CharField(max_length=50, blank=True)
    activities = models.TextField(blank=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-end_date']
    
    def __str__(self):
        return f"{self.degree} in {self.field_of_study} - {self.instructor.name}"


class StudentCertificate(models.Model):
    """Certificate issued to students upon course completion"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='certificates_earned')
    course = models.ForeignKey('course.Course', on_delete=models.CASCADE, related_name='student_certificates')
    issued_at = models.DateTimeField(auto_now_add=True)
    certificate_id = models.CharField(max_length=100, unique=True, help_text="Unique certificate ID")
    month = models.CharField(max_length=20, help_text="Month when certificate was issued")
    year = models.IntegerField(help_text="Year when certificate was issued")
    total_lessons = models.IntegerField(default=0, help_text="Total lessons in the course")
    completed_lessons = models.IntegerField(default=0, help_text="Lessons completed by student")
    
    class Meta:
        ordering = ['-issued_at']
        unique_together = ('student', 'course')
    
    def __str__(self):
        return f"{self.student.name} - {self.course.title} - {self.certificate_id}"
    
