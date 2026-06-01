from django.contrib import admin
from .models import (
    Category,
    Course,
    Module,
    Lesson,
    Product,
    LessonComment,
    CommentReply,
    CourseNotice,
    StudentNotification,
    LessonQuiz,
    QuizQuestion,
    QuizChoice,
    LessonQuizAttempt,
    StudentQuizAnswer,
)

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ['title', 'instructor', 'is_published']
    list_filter = ['is_published', 'created_at']
    search_fields = ['title', 'description']
    filter_horizontal = ['additional_instructors']

@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ['title', 'course']
    list_filter = ['course']
    search_fields = ['title']

@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ['title', 'module']
    list_filter = ['module']
    search_fields = ['title']

class QuizChoiceInline(admin.TabularInline):
    model = QuizChoice
    extra = 1

class QuizQuestionInline(admin.StackedInline):
    model = QuizQuestion
    extra = 1
    fields = ['text', 'order_index', 'expected_answer']

@admin.register(LessonQuiz)
class LessonQuizAdmin(admin.ModelAdmin):
    list_display = ['title', 'lesson', 'quiz_type', 'max_questions']
    list_filter = ['quiz_type', 'lesson__course']
    search_fields = ['title', 'lesson__title']
    inlines = [QuizQuestionInline]

@admin.register(QuizQuestion)
class QuizQuestionAdmin(admin.ModelAdmin):
    list_display = ['text', 'quiz', 'order_index']
    list_filter = ['quiz__lesson__course']
    search_fields = ['text', 'quiz__title']
    inlines = [QuizChoiceInline]

@admin.register(QuizChoice)
class QuizChoiceAdmin(admin.ModelAdmin):
    list_display = ['question', 'text', 'is_correct']
    list_filter = ['question__quiz__quiz_type', 'is_correct']
    search_fields = ['text']

@admin.register(LessonQuizAttempt)
class LessonQuizAttemptAdmin(admin.ModelAdmin):
    list_display = ['user', 'quiz', 'submitted_at', 'score', 'is_passed']
    list_filter = ['quiz__lesson__course', 'is_passed']
    search_fields = ['user__email', 'quiz__title']

@admin.register(StudentQuizAnswer)
class StudentQuizAnswerAdmin(admin.ModelAdmin):
    list_display = ['attempt', 'question', 'answer_text', 'selected_choice', 'is_correct']
    list_filter = ['is_correct']
    search_fields = ['answer_text', 'question__text']

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name']
    search_fields = ['name']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'product_type', 'price', 'is_active']
    list_filter = ['product_type', 'is_active']
    search_fields = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}


@admin.register(LessonComment)
class LessonCommentAdmin(admin.ModelAdmin):
    list_display = ['student', 'lesson', 'created_at']
    list_filter = ['created_at', 'lesson']
    search_fields = ['student__email', 'content']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(CommentReply)
class CommentReplyAdmin(admin.ModelAdmin):
    list_display = ['author', 'comment', 'created_at']
    list_filter = ['created_at']
    search_fields = ['author__email', 'content']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(CourseNotice)
class CourseNoticeAdmin(admin.ModelAdmin):
    list_display = ['title', 'course', 'posted_by', 'created_at']
    list_filter = ['course', 'created_at']
    search_fields = ['title', 'content']
    readonly_fields = ['created_at']


@admin.register(StudentNotification)
class StudentNotificationAdmin(admin.ModelAdmin):
    list_display = ['student', 'notification_type', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read', 'created_at']
    search_fields = ['student__email', 'title']
    readonly_fields = ['created_at']