from django.db import models
from django.contrib.auth import get_user_model
from course.models import Course, Lesson, Module

User = get_user_model()

class LessonProgress(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='lesson_progresses')
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE)
    is_completed = models.BooleanField(default=False)
    last_accessed = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'lesson')

    def __str__(self):
        return f"{self.user.email} - {self.lesson.title} - {'Done' if self.is_completed else 'Pending'}"

class ApprovalRequest(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'

    ACTION_COURSE_UPDATE = 'course_update'
    ACTION_MODULE_ADD = 'module_add'
    ACTION_MODULE_UPDATE = 'module_update'
    ACTION_LESSON_ADD = 'lesson_add'
    ACTION_LESSON_UPDATE = 'lesson_update'

    ACTION_CHOICES = [
        (ACTION_COURSE_UPDATE, 'Course Update'),
        (ACTION_MODULE_ADD, 'Module Added'),
        (ACTION_MODULE_UPDATE, 'Module Updated'),
        (ACTION_LESSON_ADD, 'Lesson Added'),
        (ACTION_LESSON_UPDATE, 'Lesson Updated'),
    ]

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_REJECTED, 'Rejected'),
    ]

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='approval_requests')
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name='approval_requests', null=True, blank=True)
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='approval_requests', null=True, blank=True)
    requested_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='approval_requests')
    action_type = models.CharField(max_length=30, choices=ACTION_CHOICES)
    title = models.CharField(max_length=255)
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_approval_requests')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_action_type_display()} request for {self.course.title}"


class NotificationRuleConfig(models.Model):
    """
    Singleton-like configuration for routing notifications by action -> user groups.
    """
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    rules = models.JSONField(default=dict)
    updated_at = models.DateTimeField(auto_now=True)

    ACTIONS = (
        'comment_created',
        'reply_created',
        'mention',
        'module_added',
        'module_updated',
        'lesson_added',
        'lesson_updated',
        'notice_posted',
    )

    GROUPS = ('students', 'instructors', 'admins')

    @classmethod
    def default_rules(cls):
        return {
            'comment_created': ['instructors', 'admins'],
            'reply_created': ['students', 'instructors', 'admins'],
            'mention': ['students', 'instructors', 'admins'],
            'module_added': ['students', 'instructors', 'admins'],
            'module_updated': ['students', 'instructors', 'admins'],
            'lesson_added': ['students', 'instructors', 'admins'],
            'lesson_updated': ['students', 'instructors', 'admins'],
            'notice_posted': ['students', 'instructors', 'admins'],
        }

    @classmethod
    def get_solo(cls):
        obj, created = cls.objects.get_or_create(id=1, defaults={'rules': cls.default_rules()})
        if created or not obj.rules:
            obj.rules = cls.default_rules()
            obj.save(update_fields=['rules', 'updated_at'])
        return obj

    def __str__(self):
        return "Notification Rule Configuration"
