from django.db.models import Count, Q, Prefetch
from django.shortcuts import render, get_object_or_404
from django.contrib.auth import get_user_model
from django.utils.html import escape
from django.urls import reverse
from django.views.decorators.http import require_http_methods
import re
from .models import Course, Category, Lesson
from enrollment.models import Enrollment
from .models import Product

User = get_user_model()
MENTION_PATTERN = re.compile(r'@([A-Za-z0-9_\.]+)')
TARGET_URL_PATTERN = re.compile(r'\[\[target:(.*?)\]\]')


def _resolve_lesson_course(lesson):
    return lesson.course or (lesson.module.course if lesson.module else None)


def _can_access_lesson_course(user, course):
    if course is None:
        return False
    is_enrolled = Enrollment.objects.filter(user=user, course=course).exists()
    is_instructor = (
        course.instructor_id == user.id
        or course.additional_instructors.filter(id=user.id).exists()
    )
    return is_enrolled or is_instructor or user.role == 'admin'


def _course_participants(course):
    enrolled_ids = Enrollment.objects.filter(course=course).values_list('user_id', flat=True)
    qs = User.objects.filter(
        Q(id__in=enrolled_ids) |
        Q(id=course.instructor_id) |
        Q(co_taught_courses=course) |
        Q(role='admin')
    ).distinct()
    return qs


def _render_mentions(content, role_map):
    escaped = escape(content or '')

    def repl(match):
        username = match.group(1)
        role = role_map.get(username.lower())
        if role in ('student', 'instructor'):
            return f'<span class="mention mention--{role}">@{username}</span>'
        if role:
            return f'<span class="mention">@{username}</span>'
        return f'@{username}'

    return MENTION_PATTERN.sub(repl, escaped)


def _extract_mentioned_usernames(content):
    return {m.group(1).lower() for m in MENTION_PATTERN.finditer(content or '')}


def _notify_mentions(course, actor, content, source_type, source_obj, lesson_title):
    participants = _course_participants(course).only('id', 'username', 'role')
    username_to_user = {u.username.lower(): u for u in participants}
    mentioned_ids = []
    mentioned_usernames = _extract_mentioned_usernames(content)
    for uname, user in username_to_user.items():
        if uname not in mentioned_usernames:
            continue
        if user.id == actor.id:
            continue
        if not is_group_allowed('mention', user.role):
            continue
        mentioned_ids.append(user.id)
    if not mentioned_ids:
        return

    notifications = []
    for target_id in mentioned_ids:
        notifications.append(
            StudentNotification(
                student_id=target_id,
                notification_type=source_type,
                comment=source_obj if source_type == 'comment' else None,
                reply=source_obj if source_type == 'reply' else None,
                title=f"You were mentioned in {lesson_title}",
                message=f"{actor.name} mentioned you in a discussion."
            )
        )
    StudentNotification.objects.bulk_create(notifications)


def _extract_target_url(message):
    match = TARGET_URL_PATTERN.search(message or '')
    return match.group(1) if match else ''


def course_list(request):
    courses = Course.objects.filter(is_published=True).select_related('instructor', 'category')
    categories = Category.objects.all()
    
    # Filter by category if provided
    category_id = request.GET.get('category')
    if category_id:
        courses = courses.filter(category_id=category_id)
    
    # Search functionality
    search = request.GET.get('search')
    if search:
        courses = courses.filter(title__icontains=search)

    instructor_id = request.GET.get('instructor')
    if instructor_id:
        courses = courses.filter(instructor_id=instructor_id)
    
    context = {
        'courses': courses,
        'categories': categories,
        'search': search,
        'selected_category': category_id,
        'selected_instructor': instructor_id,
    }
    return render(request, 'course/index.html', context)


def course_detail(request, course_id):
    course = get_object_or_404(Course, id=course_id, is_published=True)
    modules = course.modules.filter(is_published=True).prefetch_related(
        Prefetch('lessons', queryset=Lesson.objects.filter(is_published=True))
    )
    related_products = Product.objects.filter(is_active=True, related_courses=course).distinct()[:4]
    related_courses = Course.objects.filter(
        is_published=True,
        category=course.category,
    ).exclude(id=course.id)[:3]
    # Get first video lesson that has either video file or content_url
    video_lesson = course.lessons.filter(is_published=True, content_type='video').filter(
        Q(content_url__isnull=False) & ~Q(content_url='') |
        Q(video_file__isnull=False) & ~Q(video_file='')
    ).first()
    enrolled = False
    enrollment = None
    certificate = None
    
    if request.user.is_authenticated:
        enrolled = Enrollment.objects.filter(
            user=request.user, 
            course=course
        ).exists()
        if enrolled:
            enrollment = Enrollment.objects.get(user=request.user, course=course)
            # Check if certificate exists
            from accounts.models import StudentCertificate
            certificate = StudentCertificate.objects.filter(
                student=request.user,
                course=course
            ).first()
    
    context = {
        'course': course,
        'modules': modules,
        'enrolled': enrolled,
        'enrollment': enrollment,
        'certificate': certificate,
        'related_products': related_products,
        'related_courses': related_courses,
        'video_lesson': video_lesson,
        'categories': Category.objects.annotate(total_courses=Count('course')).order_by('name')[:8],
    }
    return render(request, 'course/detail.html', context)


def instructors_list(request):
    instructors = User.objects.filter(role='instructor').prefetch_related('courses')
    
    context = {
        'instructors': instructors,
    }
    return render(request, 'home/instructors.html', context)


# ===== COMMENT AND NOTIFICATION VIEWS =====
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponseForbidden
from django.views.decorators.http import require_http_methods
from .forms import LessonCommentForm, CommentReplyForm, CourseNoticeForm
from .models import LessonComment, CommentReply, CourseNotice, StudentNotification
from dash.models import LessonProgress
from dash.notification_rules import is_group_allowed


@login_required(login_url='login')
@require_http_methods(["POST"])
def add_lesson_comment(request, lesson_id):
    """Add a comment to a lesson (AJAX)"""
    from django.shortcuts import get_object_or_404
    
    lesson = get_object_or_404(Lesson, id=lesson_id)
    
    # Resolve course robustly (legacy lessons may not have course directly set)
    course = _resolve_lesson_course(lesson)
    if course is None:
        return JsonResponse({'error': 'Lesson is not linked to a course.'}, status=400)

    # Check if user is enrolled in the course
    is_enrolled = Enrollment.objects.filter(
        user=request.user,
        course=course
    ).exists()
    
    if not is_enrolled and request.user.role not in ['admin', 'instructor']:
        return JsonResponse({'error': 'Not authorized'}, status=403)
    
    form = LessonCommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.lesson = lesson
        comment.student = request.user
        comment.save()
        
        # Notify configured groups for new comment
        target_users = User.objects.filter(
            Q(id=course.instructor_id) |
            Q(co_taught_courses=course) |
            Q(role='admin')
        ).distinct().only('id', 'role')
        target_users = [
            user for user in target_users
            if user.id != request.user.id and is_group_allowed('comment_created', user.role)
        ]
        if target_users:
            StudentNotification.objects.bulk_create([
                StudentNotification(
                    student_id=user.id,
                    notification_type='comment',
                    comment=comment,
                    title=f"New comment on {lesson.title}",
                    message=f"{request.user.name} commented on {lesson.title}"
                )
                for user in target_users
            ])

        # Mention notifications
        _notify_mentions(
            course=course,
            actor=request.user,
            content=comment.content,
            source_type='comment',
            source_obj=comment,
            lesson_title=lesson.title,
        )
        
        return JsonResponse({
            'success': True,
            'comment_id': str(comment.id),
            'student_name': request.user.name,
            'content': comment.content,
            'created_at': comment.created_at.strftime('%Y-%m-%d %H:%M')
        })
    
    return JsonResponse({'errors': form.errors}, status=400)


@login_required(login_url='login')
@require_http_methods(["POST"])
def reply_to_comment(request, comment_id):
    """Reply to a lesson comment (AJAX)"""
    comment = get_object_or_404(LessonComment, id=comment_id)

    course = _resolve_lesson_course(comment.lesson)
    if not _can_access_lesson_course(request.user, course):
        return JsonResponse({'error': 'Not authorized'}, status=403)
    
    form = CommentReplyForm(request.POST)
    if form.is_valid():
        reply = form.save(commit=False)
        reply.comment = comment
        reply.author = request.user
        reply.save()
        
        # Notify original comment owner when another user replies
        if comment.student_id != request.user.id and is_group_allowed('reply_created', comment.student.role):
            StudentNotification.objects.create(
                student=comment.student,
                notification_type='reply',
                reply=reply,
                title=f"Reply to your comment on {comment.lesson.title}",
                message=f"{request.user.name} replied to your comment"
            )

        # Mention notifications from reply content
        _notify_mentions(
            course=course,
            actor=request.user,
            content=reply.content,
            source_type='reply',
            source_obj=reply,
            lesson_title=comment.lesson.title,
        )
        
        return JsonResponse({
            'success': True,
            'reply_id': str(reply.id),
            'author_name': request.user.name,
            'content': reply.content,
            'created_at': reply.created_at.strftime('%Y-%m-%d %H:%M')
        })
    
    return JsonResponse({'errors': form.errors}, status=400)


@login_required(login_url='login')
@require_http_methods(["GET"])
def get_lesson_comments(request, lesson_id):
    """Get all comments for a lesson (AJAX)"""
    lesson = get_object_or_404(Lesson, id=lesson_id)
    course = _resolve_lesson_course(lesson)
    role_map = {}
    if course:
        role_map = {
            user.username.lower(): user.role
            for user in _course_participants(course).only('username', 'role')
        }
    
    comments = LessonComment.objects.filter(lesson=lesson).select_related('student').prefetch_related('replies__author')
    
    comment_list = []
    for comment in comments:
        replies = [{
            'id': str(reply.id),
            'author_name': reply.author.name,
            'author_role': reply.author.role,
            'content': reply.content,
            'rendered_content': _render_mentions(reply.content, role_map),
            'created_at': reply.created_at.strftime('%Y-%m-%d %H:%M')
        } for reply in comment.replies.all().order_by('created_at')]
        
        comment_list.append({
            'id': str(comment.id),
            'student_name': comment.student.name,
            'content': comment.content,
            'rendered_content': _render_mentions(comment.content, role_map),
            'created_at': comment.created_at.strftime('%Y-%m-%d %H:%M'),
            'replies': replies
        })
    
    return JsonResponse({'comments': comment_list})


@login_required(login_url='login')
@require_http_methods(["GET"])
def lesson_mention_users(request, lesson_id):
    lesson = get_object_or_404(Lesson, id=lesson_id)
    course = _resolve_lesson_course(lesson)
    if not _can_access_lesson_course(request.user, course):
        return JsonResponse({'error': 'Not authorized'}, status=403)

    query = request.GET.get('q', '').strip()
    if len(query) < 1:
        return JsonResponse({'users': []})

    participants = _course_participants(course).filter(
        Q(username__icontains=query) | Q(name__icontains=query)
    ).only('id', 'name', 'username', 'role')[:12]

    users = [{
        'id': str(user.id),
        'name': user.name,
        'username': user.username,
        'role': user.role,
    } for user in participants]
    return JsonResponse({'users': users})


@login_required(login_url='login')
@require_http_methods(["GET"])
def get_student_notifications(request):
    """Get all notifications for logged-in student (AJAX)"""
    notifications = StudentNotification.objects.filter(student=request.user).select_related(
        'comment__lesson', 'reply__comment__lesson', 'notice__course'
    )
    
    notif_list = []
    for notif in notifications:
        target_url = ''
        if notif.comment and notif.comment.lesson and notif.comment.lesson.module:
            lesson = notif.comment.lesson
            course = _resolve_lesson_course(lesson)
            if course:
                target_url = reverse(
                    'lesson_view',
                    kwargs={
                        'course_id': course.id,
                        'module_id': lesson.module.id,
                        'lesson_id': lesson.id,
                    }
                )
        elif notif.reply and notif.reply.comment and notif.reply.comment.lesson and notif.reply.comment.lesson.module:
            lesson = notif.reply.comment.lesson
            course = _resolve_lesson_course(lesson)
            if course:
                target_url = reverse(
                    'lesson_view',
                    kwargs={
                        'course_id': course.id,
                        'module_id': lesson.module.id,
                        'lesson_id': lesson.id,
                    }
                )
        elif notif.notice and notif.notice.course:
            target_url = reverse('course_modules', kwargs={'course_id': notif.notice.course.id})
        elif notif.notification_type == 'update':
            target_url = _extract_target_url(notif.message)

        notif_list.append({
            'id': str(notif.id),
            'type': notif.notification_type,
            'title': notif.title,
            'message': notif.message,
            'is_read': notif.is_read,
            'target_url': target_url,
            'created_at': notif.created_at.strftime('%Y-%m-%d %H:%M'),
            'course_title': notif.notice.course.title if notif.notice else (
                (notif.comment.lesson.course.title if notif.comment and notif.comment.lesson.course else '') or (
                    notif.comment.lesson.module.course.title
                    if notif.comment and notif.comment.lesson.module and notif.comment.lesson.module.course
                    else ''
                ) or (
                    (notif.reply.comment.lesson.course.title if notif.reply and notif.reply.comment.lesson.course else '')
                ) or (
                    notif.reply.comment.lesson.module.course.title
                    if notif.reply and notif.reply.comment.lesson.module and notif.reply.comment.lesson.module.course
                    else ''
                )
            )
        })
    
    return JsonResponse({'notifications': notif_list})


@login_required(login_url='login')
@require_http_methods(["POST"])
def mark_notification_read(request, notification_id):
    """Mark a notification as read (AJAX)"""
    notification = get_object_or_404(StudentNotification, id=notification_id, student=request.user)
    notification.is_read = True
    notification.save()
    
    return JsonResponse({'success': True})


@login_required(login_url='login')
@require_http_methods(["POST"])
def post_course_notice(request, course_id):
    """Post a notice for a course (instructor/admin only)"""
    course = get_object_or_404(Course, id=course_id)
    
    # Check authorization
    is_main_instructor = course.instructor_id == request.user.id
    is_additional_instructor = course.additional_instructors.filter(id=request.user.id).exists()
    if request.user.role != 'admin' and not (is_main_instructor or is_additional_instructor):
        return HttpResponseForbidden("You don't have permission to post notices for this course")
    
    form = CourseNoticeForm(request.POST)
    if form.is_valid():
        notice = form.save(commit=False)
        notice.course = course
        notice.posted_by = request.user
        notice.save()
        
        # Notify configured groups for notice event
        recipients = _course_participants(course).exclude(id=request.user.id).only('id', 'role')
        notifications_to_create = []
        for user in recipients:
            if not is_group_allowed('notice_posted', user.role):
                continue
            notifications_to_create.append(
                StudentNotification(
                    student_id=user.id,
                    notification_type='notice',
                    notice=notice,
                    title=f"New notice: {notice.title}",
                    message=f"New notice in {course.title}"
                )
            )
        StudentNotification.objects.bulk_create(notifications_to_create)
        
        return JsonResponse({'success': True, 'notice_id': str(notice.id)})
    
    return JsonResponse({'errors': form.errors}, status=400)
