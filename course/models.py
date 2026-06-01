import uuid
from django.db import models
from django.conf import settings



User = settings.AUTH_USER_MODEL

class Category(models.Model):
    name = models.CharField(max_length=100)
    image = models.ImageField(upload_to="category/",null=True,blank=True)
    description = models.TextField(null=True,blank=True)
    class Meta:
        verbose_name_plural = "Categories"
    def courses(self):
        counter =Course.objects.filter(category=self.id).count()
        return counter
    def __str__(self):
        return self.name
    

class Course(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    instructor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='courses')
    additional_instructors = models.ManyToManyField(User, related_name='co_taught_courses', blank=True)
    title = models.CharField(max_length=255)
    image = models.ImageField(upload_to='courses/', null=True, blank=True)
    description = models.TextField()
    category = models.ForeignKey(Category,on_delete=models.SET_NULL,null=True,blank=True)
    duration = models.IntegerField(null=True,blank=True,help_text="in months")
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    is_published = models.BooleanField(default=False)
    rating = models.FloatField(null=True,blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def lessons(self):
        counter =Lesson.objects.filter(course=self.id).count()
        return counter
    
    def modules(self):
        counter =Module.objects.filter(course=self.id).count()
        return counter
    
    def students(self):
        from enrollment.models import Enrollment
        counter = Enrollment.objects.filter(course=self.id).count()
        return counter
    
    def get_total_lessons(self):
        return Lesson.objects.filter(module__course=self).count()
    
    def __str__(self):
        return self.title


class Product(models.Model):
    PRODUCT_TYPES = (
        ('software', 'Software'),
        ('plugin', 'Plugin'),
    )

    name = models.CharField(max_length=180)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='products/', null=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    product_type = models.CharField(max_length=20, choices=PRODUCT_TYPES, default='plugin')
    related_courses = models.ManyToManyField(Course, related_name='related_products', blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name
    
class Module(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='modules')
    title = models.CharField(max_length=255)
    order_index = models.PositiveIntegerField()
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ['order_index']

    def __str__(self):
        return f"{self.course.title} - {self.title}"

class Lesson(models.Model):
    CONTENT_TYPES = (
        ('video', 'Video Upload'),
        ('youtube', 'YouTube'),
        ('pdf', 'PDF'),
        ('text', 'Text'),
        ('quiz', 'Quiz'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False,unique=True)
    course = models.ForeignKey(Course,on_delete=models.CASCADE,related_name='lessons',null=True,blank=True)
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name='lessons',null=True,blank=True)
    title = models.CharField(max_length=255)
    content_type = models.CharField(max_length=10, choices=CONTENT_TYPES,default='video')
    content_url = models.TextField(blank=True, null=True, help_text="YouTube embed code, PDF URL, or video URL")
    content_text = models.TextField(blank=True, null=True)
    video_file = models.FileField(upload_to='lesson_videos/', blank=True, null=True, help_text="Upload video file (MP4, WebM, etc.)")
    description = models.TextField(blank=True, null=True, help_text="Lesson description")

    duration = models.PositiveIntegerField(help_text="in minutes", default=0)
    order_index = models.PositiveIntegerField()
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ['order_index']

    def __str__(self):
        return self.title


class LessonQuiz(models.Model):
    QUIZ_TYPES = (
        ('short', 'Short Answer'),
        ('mcq', 'Multiple Choice'),
    )

    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='quizzes')
    title = models.CharField(max_length=255, default='Lesson Quiz')
    quiz_type = models.CharField(max_length=10, choices=QUIZ_TYPES, default='mcq')
    max_questions = models.PositiveIntegerField(default=10, help_text='Suggested number of questions')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['lesson_id', 'id']

    def __str__(self):
        return f"{self.lesson.title} - {self.title}"


class QuizQuestion(models.Model):
    QUESTION_TYPES = (
        ('short', 'Short Answer'),
        ('mcq', 'Multiple Choice'),
    )

    quiz = models.ForeignKey(LessonQuiz, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField()
    order_index = models.PositiveIntegerField(default=1)
    question_type = models.CharField(max_length=10, choices=QUESTION_TYPES, default='short')
    expected_answer = models.TextField(blank=True, null=True, help_text='Optional exact answer used for automatic grading on short answer quizzes')

    class Meta:
        ordering = ['order_index']

    def __str__(self):
        return f"{self.quiz.title} - Question {self.order_index}"


class QuizChoice(models.Model):
    question = models.ForeignKey(QuizQuestion, on_delete=models.CASCADE, related_name='choices')
    text = models.CharField(max_length=255)
    is_correct = models.BooleanField(default=False)
    order_index = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ['order_index']

    def __str__(self):
        return self.text


class LessonQuizAttempt(models.Model):
    quiz = models.ForeignKey(LessonQuiz, on_delete=models.CASCADE, related_name='attempts')
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    submitted_at = models.DateTimeField(auto_now_add=True)
    score = models.FloatField(null=True, blank=True)
    total_questions = models.PositiveIntegerField(default=0)
    is_passed = models.BooleanField(default=False)
    marks = models.FloatField(default=0, help_text="Final marks after applying attempt-based deduction")
    attempt_number = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ['-submitted_at']

    def __str__(self):
        return f"{self.user.email} - {self.quiz.title} - {self.submitted_at:%Y-%m-%d %H:%M}"
    
    def calculate_marks(self):
        """Calculate marks based on attempt number"""
        if not self.is_passed:
            return 0
        # 1st attempt: 100%, 2nd: 90%, 3+: 80%
        if self.attempt_number == 1:
            return 100
        elif self.attempt_number == 2:
            return 90
        else:
            return 80


class StudentQuizAnswer(models.Model):
    attempt = models.ForeignKey(LessonQuizAttempt, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(QuizQuestion, on_delete=models.CASCADE)
    selected_choice = models.ForeignKey(QuizChoice, on_delete=models.SET_NULL, null=True, blank=True)
    answer_text = models.TextField(blank=True, null=True)
    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return f"Answer for {self.question.text[:35]}..."


class LessonComment(models.Model):
    """Comments on lessons by enrolled students"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='comments')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='lesson_comments')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Comment by {self.student.email} on {self.lesson.title}"


class CommentReply(models.Model):
    """Replies to lesson comments"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    comment = models.ForeignKey(LessonComment, on_delete=models.CASCADE, related_name='replies')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='comment_replies')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Reply by {self.author.email}"


class CourseNotice(models.Model):
    """Notices posted by instructors/admins for students"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='notices')
    posted_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posted_notices')
    title = models.CharField(max_length=255)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.course.title} - {self.title}"


class StudentNotification(models.Model):
    """Notifications for students about comments, course updates, and notices"""
    NOTIFICATION_TYPES = (
        ('comment', 'New Comment'),
        ('reply', 'Comment Reply'),
        ('notice', 'Course Notice'),
        ('update', 'Course Update'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    
    # Related objects - only one will be populated depending on type
    comment = models.ForeignKey(LessonComment, on_delete=models.CASCADE, null=True, blank=True)
    reply = models.ForeignKey(CommentReply, on_delete=models.CASCADE, null=True, blank=True)
    notice = models.ForeignKey(CourseNotice, on_delete=models.CASCADE, null=True, blank=True)
    
    title = models.CharField(max_length=255)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Notification for {self.student.email} - {self.notification_type}"