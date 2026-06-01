
import json
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.http import JsonResponse, HttpResponse
from enrollment.models import Enrollment
from course.models import (
    Course,
    Module,
    Lesson,
    LessonQuiz,
    QuizQuestion,
    QuizChoice,
    LessonQuizAttempt,
    StudentQuizAnswer,
)
from course.models import StudentNotification
from .models import LessonProgress, NotificationRuleConfig, ApprovalRequest
from django.contrib.auth import get_user_model
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Max
from django.urls import reverse
from django.utils import timezone
from .forms import (
    PermissionForm,
    GrantAccessForm,
    CourseEditForm,
    UserEditForm,
    UserCreateForm,
    EnrollmentInlineForm,
    ModuleEditForm,
    LessonEditForm,
    LessonQuizMetaForm,
    QuizQuestionForm,
    NotificationRuleConfigForm,
)
from .notification_rules import is_group_allowed

User = get_user_model()


def _can_edit_course(user, course):
    if user.role == 'admin':
        return True
    return course.instructor_id == user.id or course.additional_instructors.filter(id=user.id).exists()


def _course_notify_users(course, action, actor_id=None):
    enrolled_ids = list(Enrollment.objects.filter(course=course).values_list('user_id', flat=True))
    instructor_ids = [course.instructor_id] + list(course.additional_instructors.values_list('id', flat=True))
    user_ids = set(enrolled_ids + instructor_ids)
    if actor_id:
        user_ids.discard(actor_id)
    if not user_ids:
        return []
    users = User.objects.filter(id__in=user_ids).only('id', 'role')
    return [u for u in users if is_group_allowed(action, u.role)]


def _create_approval_request(course, user, action_type, title, message, module=None, lesson=None):
    if user.role == 'admin':
        return None

    approval_request, created = ApprovalRequest.objects.get_or_create(
        course=course,
        action_type=action_type,
        module=module,
        lesson=lesson,
        status=ApprovalRequest.STATUS_PENDING,
        defaults={
            'requested_by': user,
            'title': title,
            'message': message,
        }
    )
    if not created:
        approval_request.title = title
        approval_request.message = message
        approval_request.requested_by = user
        approval_request.updated_at = timezone.now()
        approval_request.save(update_fields=['title', 'message', 'requested_by', 'updated_at'])
    return approval_request


def _notify_course_update(course, actor, action, title, message):
    targets = _course_notify_users(course, action=action, actor_id=actor.id)
    if not targets:
        return
    StudentNotification.objects.bulk_create([
        StudentNotification(
            student_id=user.id,
            notification_type='update',
            title=title,
            message=message,
        )
        for user in targets
    ])

@login_required(login_url='login')
def add_course(request):
    if request.user.role not in ['admin', 'instructor']:
        return redirect('student_dashboard')

    if request.method == 'POST':
        form = CourseEditForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            course = form.save(commit=False)
            if request.user.role != 'admin':
                course.instructor = request.user
                course.is_published = False
            course.save()
            if 'additional_instructors' in form.cleaned_data:
                form.save_m2m()
            messages.success(request, 'Course created successfully!')
            return redirect('edit_course', course_id=course.id)
    else:
        form = CourseEditForm(user=request.user)

    return render(request, 'dash/add_course.html', {
        'form': form,
    })


@login_required(login_url='login')
def add_module(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    if not _can_edit_course(request.user, course):
        return redirect('student_dashboard')
    if request.method == 'POST':
        form = ModuleEditForm(request.POST)
        if form.is_valid():
            module = form.save(commit=False)
            module.course = course
            if request.user.role != 'admin':
                module.is_published = False
            module.save()
            if request.user.role != 'admin':
                _create_approval_request(
                    course=course,
                    user=request.user,
                    action_type=ApprovalRequest.ACTION_MODULE_ADD,
                    title='New module approval requested',
                    message=f'{request.user.name} added module "{module.title}" to {course.title}.',
                    module=module,
                )
                messages.warning(request, 'Module added. It will remain hidden until admin approval.')
            else:
                messages.success(request, 'Module added successfully!')
            target_url = reverse('course_modules', kwargs={'course_id': course.id})
            _notify_course_update(
                course=course,
                actor=request.user,
                action='module_added',
                title=f"New module added in {course.title}",
                message=f"{request.user.name} added module '{module.title}'. [[target:{target_url}]]",
            )
            return redirect('edit_course', course_id=course.id)
    else:
        form = ModuleEditForm()
    return render(request, 'dash/edit_module.html', {
        'course': course,
        'form': form,
        'module': None,
        'is_create': True,
    })


@login_required(login_url='login')
def add_lesson(request, course_id, module_id):
    course = get_object_or_404(Course, id=course_id)
    module = get_object_or_404(Module, id=module_id, course=course)
    if not _can_edit_course(request.user, course):
        return redirect('student_dashboard')
    if request.method == 'POST':
        form = LessonEditForm(request.POST, request.FILES)
        if form.is_valid():
            lesson = form.save(commit=False)
            lesson.module = module
            lesson.course = course
            if request.user.role != 'admin':
                lesson.is_published = False
            lesson.save()
            if request.user.role != 'admin':
                _create_approval_request(
                    course=course,
                    user=request.user,
                    action_type=ApprovalRequest.ACTION_LESSON_ADD,
                    title='New lesson approval requested',
                    message=f'{request.user.name} added lesson "{lesson.title}" in module "{module.title}".',
                    module=module,
                    lesson=lesson,
                )
                messages.warning(request, 'Lesson added. It will remain hidden until admin approval.')
            else:
                messages.success(request, 'Lesson added successfully!')
            target_url = reverse(
                'lesson_view',
                kwargs={'course_id': course.id, 'module_id': module.id, 'lesson_id': lesson.id}
            )
            _notify_course_update(
                course=course,
                actor=request.user,
                action='lesson_added',
                title=f"New lesson added in {course.title}",
                message=f"{request.user.name} added lesson '{lesson.title}' in module '{module.title}'. [[target:{target_url}]]",
            )
            return redirect('edit_course', course_id=course.id)
    else:
        form = LessonEditForm()
    return render(request, 'dash/edit_lesson.html', {
        'course': course,
        'module': module,
        'form': form,
        'lesson': None,
        'is_create': True,
    })
@login_required(login_url='login')
def student_dashboard(request):
    user = request.user
    role = getattr(user, 'role', 'student')

    context = {
        'role': role.capitalize(),
    }

    if role == 'admin':
        context['all_courses'] = Course.objects.all()
        context['all_users'] = User.objects.all()
        context['total_users'] = User.objects.count()
        context['pending_approval_count'] = ApprovalRequest.objects.filter(status=ApprovalRequest.STATUS_PENDING).count()
    elif role == 'instructor':
        context['instructor_courses'] = Course.objects.filter(
            Q(instructor=user) | Q(additional_instructors=user)
        ).distinct()
    else:
        # Default student behavior
        enrollments = Enrollment.objects.filter(
            user=user
        ).select_related('course', 'course__instructor').prefetch_related('course__modules', 'course__student_certificates')
        context['enrollments'] = enrollments
        context['enrolled_count'] = enrollments.count()
        context['completed_count'] = enrollments.filter(is_completed=True).count()
        context['in_progress_enrollments'] = enrollments.filter(is_completed=False)
        context['completed_enrollments'] = enrollments.filter(is_completed=True)
    
    return render(request, 'dash/index.html', context)

@login_required(login_url='login')
def course_modules(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    
    is_enrolled = Enrollment.objects.filter(
        user=request.user,
        course=course
    ).exists()
    is_instructor = course.instructor_id == request.user.id or course.additional_instructors.filter(id=request.user.id).exists()

    if not (is_enrolled or is_instructor or request.user.role == 'admin'):
        return redirect('login')

    if not course.is_published and not (is_instructor or request.user.role == 'admin'):
        messages.warning(request, 'This course is temporarily unavailable until admin approval is complete.')
        return redirect('student_dashboard')

    if is_instructor or request.user.role == 'admin':
        modules = course.modules.all().prefetch_related('lessons')
    else:
        from django.db.models import Prefetch
        modules = course.modules.filter(is_published=True).prefetch_related(
            Prefetch('lessons', queryset=Lesson.objects.filter(is_published=True))
        )
    enrollment = None
    
    if is_enrolled:
        enrollment = Enrollment.objects.get(user=request.user, course=course)
    
    # For students: get completion status for each lesson
    lesson_completion = {}
    if request.user.role in ['student', 'viewer']:
        from dash.models import LessonProgress
        completed_lessons = LessonProgress.objects.filter(
            user=request.user,
            course=course,
            is_completed=True
        ).values_list('lesson_id', flat=True)
        lesson_completion = {str(lesson_id): True for lesson_id in completed_lessons}
    
    context = {
        'course': course,
        'modules': modules,
        'enrollment': enrollment,
        'can_manage_course': is_instructor or request.user.role == 'admin',
        'lesson_completion': lesson_completion,
    }
    return render(request, 'dash/course_detail.html', context)


@login_required(login_url='login')
def lesson_view(request, course_id, module_id, lesson_id):
    course = get_object_or_404(Course, id=course_id)
    module = get_object_or_404(Module, id=module_id, course=course)
    lesson = get_object_or_404(Lesson, id=lesson_id, module=module)

    # Check enrollment and access rights
    is_enrolled = Enrollment.objects.filter(
        user=request.user,
        course=course
    ).exists()
    is_instructor = course.instructor_id == request.user.id or course.additional_instructors.filter(id=request.user.id).exists()

    if not (is_enrolled or is_instructor or request.user.role == 'admin'):
        return redirect('login')

    if not course.is_published and not (is_instructor or request.user.role == 'admin'):
        messages.warning(request, 'This course is temporarily unavailable until admin approval is complete.')
        return redirect('student_dashboard')

    if not module.is_published and not (is_instructor or request.user.role == 'admin'):
        messages.warning(request, 'This module is temporarily unavailable until admin approval is complete.')
        return redirect('course_modules', course_id=course.id)

    if not lesson.is_published and not (is_instructor or request.user.role == 'admin'):
        messages.warning(request, 'This lesson is temporarily unavailable until admin approval is complete.')
        return redirect('course_modules', course_id=course.id)

    # Quiz context
    lesson_quiz = lesson.quizzes.first()
    quiz_form = None
    latest_quiz_attempt = None
    
    if lesson_quiz:
        latest_quiz_attempt = LessonQuizAttempt.objects.filter(
            quiz=lesson_quiz,
            user=request.user
        ).order_by('-submitted_at').first()

        if request.method == 'POST':
            from .forms import LessonQuizForm
            quiz_form = LessonQuizForm(lesson_quiz, request.POST)
            if quiz_form.is_valid():
                # Calculate attempt number
                attempt_count = LessonQuizAttempt.objects.filter(
                    quiz=lesson_quiz,
                    user=request.user
                ).count()
                attempt_number = attempt_count + 1
                
                # Check if this is a short answer quiz
                is_short_answer_quiz = lesson_quiz.quiz_type == 'short'
                
                attempt = LessonQuizAttempt.objects.create(
                    quiz=lesson_quiz,
                    lesson=lesson,
                    user=request.user,
                    total_questions=lesson_quiz.questions.count(),
                    attempt_number=attempt_number,
                )
                correct_count = 0
                for question in lesson_quiz.questions.all():
                    answer_value = quiz_form.cleaned_data.get(f'question_{question.id}')
                    answer = StudentQuizAnswer(attempt=attempt, question=question)
                    if question.question_type == 'mcq':
                        selected_choice = question.choices.filter(id=answer_value).first()
                        answer.selected_choice = selected_choice
                        answer.answer_text = selected_choice.text if selected_choice else ''
                        answer.is_correct = bool(selected_choice and selected_choice.is_correct)
                    else:
                        answer.answer_text = answer_value.strip() if answer_value else ''
                        expected = (question.expected_answer or '').strip()
                        answer.is_correct = bool(expected and answer.answer_text.lower() == expected.lower())
                    answer.save()
                    if answer.is_correct:
                        correct_count += 1

                attempt.score = round(100 * correct_count / max(attempt.total_questions, 1), 2)
                
                # For short answer quizzes, mark as passed if any answer submitted
                if is_short_answer_quiz:
                    attempt.is_passed = True
                    attempt.score = 100  # Short answer quizzes are marked automatically
                else:
                    # For MCQ, require 50% correct
                    attempt.is_passed = attempt.score >= 50
                
                # Calculate marks based on attempt number only if passed
                if attempt.is_passed:
                    if attempt_number == 1:
                        attempt.marks = 100
                    elif attempt_number == 2:
                        attempt.marks = 90
                    else:
                        attempt.marks = 80
                else:
                    attempt.marks = 0
                
                attempt.save(update_fields=['score', 'is_passed', 'marks', 'attempt_number'])

                # Only mark as complete if passed
                if attempt.is_passed and request.user.role in ['student', 'viewer']:
                    lesson_progress, _ = LessonProgress.objects.get_or_create(
                        user=request.user,
                        course=course,
                        lesson=lesson,
                        defaults={'is_completed': True}
                    )
                    if not lesson_progress.is_completed:
                        lesson_progress.is_completed = True
                        lesson_progress.save(update_fields=['is_completed'])

                messages.success(request, 'Quiz submitted successfully.')
                return redirect('lesson_view', course_id=course.id, module_id=module.id, lesson_id=lesson.id)
        else:
            from .forms import LessonQuizForm
            quiz_form = LessonQuizForm(lesson_quiz)
    else:
        # No quiz for this lesson - auto-complete
        if request.user.role in ['student', 'viewer']:
            lesson_progress, _ = LessonProgress.objects.get_or_create(
                user=request.user,
                course=course,
                lesson=lesson,
                defaults={'is_completed': True}
            )

    # Get all lessons in this module
    lessons_in_module = list(module.lessons.all().order_by('order_index'))
    current_index = next((i for i, value in enumerate(lessons_in_module) if value.id == lesson.id), 0)
    previous_lesson = lessons_in_module[current_index - 1] if current_index > 0 else None
    next_lesson = lessons_in_module[current_index + 1] if current_index + 1 < len(lessons_in_module) else None

    # Determine if this is the last lesson and get next module
    all_modules = list(course.modules.all().order_by('order_index'))
    current_module_index = next((i for i, value in enumerate(all_modules) if value.id == module.id), 0)
    next_module = all_modules[current_module_index + 1] if current_module_index + 1 < len(all_modules) else None
    next_module_first_lesson = None
    if next_module:
        next_module_first_lesson = next_module.lessons.first()
    is_last_lesson = next_lesson is None and next_module is None

    # Check if current lesson is already completed
    lesson_progress = None
    if request.user.role in ['student', 'viewer']:
        lesson_progress, created = LessonProgress.objects.get_or_create(
            user=request.user,
            course=course,
            lesson=lesson,
            defaults={'is_completed': False}
        )

    # Enforce sequential access for students (check previous lesson completion)
    can_access_next = True
    if request.user.role in ['student', 'viewer'] and previous_lesson:
        prev_progress = LessonProgress.objects.filter(
            user=request.user,
            lesson=previous_lesson,
            is_completed=True
        ).exists()
        if not prev_progress:
            can_access_next = False

    # Update enrollment progress based on completed lessons count
    if request.user.role in ['student', 'viewer']:
        enrollment = Enrollment.objects.get(user=request.user, course=course)
        enrollment.update_progress()

    context = {
        'course': course,
        'module': module,
        'lesson': lesson,
        'lessons_in_module': lessons_in_module,
        'previous_lesson': previous_lesson,
        'next_lesson': next_lesson,
        'next_module': next_module,
        'next_module_first_lesson': next_module_first_lesson,
        'is_last_lesson': is_last_lesson,
        'lesson_progress': lesson_progress,
        'can_access_next': can_access_next,
        'lesson_quiz': lesson_quiz,
        'quiz_form': quiz_form,
        'latest_quiz_attempt': latest_quiz_attempt,
    }
    return render(request, 'dash/lesson_view.html', context)


@login_required(login_url='login')
@require_http_methods(["POST"])
def mark_lesson_complete(request, course_id, module_id, lesson_id):
    """Mark a lesson as complete via AJAX or form submission"""
    course = get_object_or_404(Course, id=course_id)
    module = get_object_or_404(Module, id=module_id, course=course)
    lesson = get_object_or_404(Lesson, id=lesson_id, module=module)
    
    # Check enrollment
    is_enrolled = Enrollment.objects.filter(user=request.user, course=course).exists()
    if not (is_enrolled or request.user.role in ['admin', 'instructor']):
        return JsonResponse({'error': 'Not enrolled'}, status=403)
    
    # Mark lesson as complete
    progress, created = LessonProgress.objects.get_or_create(
        user=request.user,
        course=course,
        lesson=lesson,
        defaults={'is_completed': True}
    )
    
    if not created and not progress.is_completed:
        progress.is_completed = True
        progress.save()
    
    # Update enrollment progress and check for completion
    enrollment = Enrollment.objects.get(user=request.user, course=course)
    enrollment.update_progress()
    
    # Check if course just completed
    is_fully_complete = enrollment.is_completed
    
    return JsonResponse({
        'success': True,
        'lesson_id': str(lesson.id),
        'is_completed': True,
        'course_completed': is_fully_complete,
        'progress': enrollment.progress,
        'message': 'Lesson marked as complete!'
    })


@login_required(login_url='login')
def course_completion(request, course_id):
    """Display course completion page with certificate option"""
    course = get_object_or_404(Course, id=course_id)
    
    # Check if user is enrolled
    enrollment = get_object_or_404(Enrollment, user=request.user, course=course)
    
    # Check if course is actually completed
    if not enrollment.is_completed:
        return redirect('course_modules', course_id=course_id)
    
    context = {
        'course': course,
        'enrollment': enrollment,
    }
    return render(request, 'dash/course_completion.html', context)


@login_required(login_url='login')
def view_certificate(request, course_id):
    """View course completion certificate"""
    course = get_object_or_404(Course, id=course_id)
    enrollment = get_object_or_404(Enrollment, user=request.user, course=course)
    
    if not enrollment.is_completed:
        messages.error(request, 'You must complete the course to view the certificate.')
        return redirect('course_modules', course_id=course_id)
    
    context = {
        'course': course,
        'user': request.user,
        'enrollment': enrollment,
        'completion_date': enrollment.completed_at.strftime('%B %d, %Y') if enrollment.completed_at else 'N/A',
    }
    return render(request, 'dash/certificate.html', context)


@login_required(login_url='login')
def download_certificate(request, course_id):
    """Download course completion certificate as PDF"""
    try:
        from reportlab.lib.pagesizes import landscape, A4
        from reportlab.pdfgen import canvas
        from reportlab.lib.units import inch
        from reportlab.lib.colors import HexColor
        from io import BytesIO
    except ImportError:
        messages.error(request, 'PDF generation is not available.')
        return redirect('view_certificate', course_id=course_id)
    
    course = get_object_or_404(Course, id=course_id)
    enrollment = get_object_or_404(Enrollment, user=request.user, course=course)
    
    if not enrollment.is_completed:
        messages.error(request, 'You must complete the course to download the certificate.')
        return redirect('course_modules', course_id=course_id)
    
    completion_date = enrollment.completed_at.strftime('%B %d, %Y') if enrollment.completed_at else 'Date'
    
    
    # ReportLab PDF generation
    width, height = landscape(A4)
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=landscape(A4))
    
    # Set font and colors
    primary_color = HexColor('#667eea')
    secondary_color = HexColor('#764ba2')
    
    # Header
    p.setFont("Helvetica-Bold", 24)
    p.setFillColor(primary_color)
    p.drawString(0.5 * inch, height - 1 * inch, "CODENEST")
    
    p.setFont("Helvetica-Bold", 40)
    p.setFillColor(HexColor('#333333'))
    p.drawString(1.5 * inch, height - 1.8 * inch, "CERTIFICATE OF COMPLETION")
    
    # Body
    p.setFont("Helvetica", 14)
    p.setFillColor(HexColor('#555555'))
    p.drawString(2 * inch, height - 2.8 * inch, "This is to certify that")
    
    p.setFont("Helvetica-Bold", 28)
    p.setFillColor(primary_color)
    p.drawString(1.5 * inch, height - 3.8 * inch, request.user.name)
    
    p.setFont("Helvetica", 14)
    p.setFillColor(HexColor('#555555'))
    p.drawString(1.5 * inch, height - 4.5 * inch, "has successfully completed the course:")
    
    p.setFont("Helvetica-Bold", 20)
    p.setFillColor(secondary_color)
    # Truncate course title if too long
    course_title = course.title[:60] if len(course.title) > 60 else course.title
    p.drawString(1.5 * inch, height - 5.3 * inch, course_title)
    
    p.setFont("Helvetica", 12)
    p.setFillColor(HexColor('#666666'))
    p.drawString(1.5 * inch, height - 6 * inch, "with dedication, perseverance, and outstanding effort.")
    
    # Completion date
    p.drawString(1.5 * inch, height - 6.5 * inch, f"Completion Date: {completion_date}")
    
    # Footer
    p.setFont("Helvetica", 10)
    p.setFillColor(HexColor('#666666'))
    
    # Signature
    p.drawString(0.7 * inch, height - 8.5 * inch, "_______________")
    p.drawString(0.7 * inch, height - 8.8 * inch, "Director")
    p.drawString(0.6 * inch, height - 9.1 * inch, "CodeNest Academy")
    
    # Seal
    p.setFont("Helvetica-Bold", 12)
    p.setFillColor(primary_color)
    p.drawString(3.3 * inch, height - 8.8 * inch, "★")
    p.drawString(3.1 * inch, height - 9 * inch, "OFFICIAL")
    p.drawString(3.1 * inch, height - 9.2 * inch, "CERTIFICATE")
    
    # Certificate info
    p.setFont("Helvetica", 10)
    p.setFillColor(HexColor('#666666'))
    p.drawString(5.5 * inch, height - 8.5 * inch, f"ID: {str(request.user.id)[:8]}-{str(course.id)[:8]}")
    p.drawString(5.2 * inch, height - 8.8 * inch, "Issued by: CodeNest Platform")
    p.drawString(5.3 * inch, height - 9.1 * inch, f"Valid From: {completion_date}")
    
    p.save()
    buffer.seek(0)
    
    response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Certificate_{course.title.replace(" ", "_")}.pdf"'
    return response


@login_required(login_url='login')
def manage_permissions(request):
    if request.user.role != 'admin':
        return redirect('student_dashboard')
    
    users = User.objects.all()
    selected_user = None
    selected_user_id = request.GET.get('user_id') or request.POST.get('user_id')
    
    if selected_user_id:
        selected_user = get_object_or_404(User, id=selected_user_id)
    
    if request.method == 'POST':
        target_user = get_object_or_404(User, id=request.POST.get('user_id'))
        form = PermissionForm(request.POST, instance=target_user)
        if form.is_valid():
            form.save()
            messages.success(request, f"Updated {target_user.email}'s role to {form.cleaned_data['role']}.")
            return redirect('manage_permissions')
    
    return render(request, 'dash/manage_permissions.html', {
        'users': users, 
        'form': PermissionForm(), 
        'selected_user': selected_user,
        'selected_user_id': selected_user_id
    })


@login_required(login_url='login')
def grant_course_access(request):
    if request.user.role != 'admin':
        return redirect('student_dashboard')

    if request.method == 'POST':
        form = GrantAccessForm(request.POST)
        if form.is_valid():
            enrollment, created = Enrollment.objects.get_or_create(
                user=form.cleaned_data['user'], 
                course=form.cleaned_data['course'],
                defaults={'progress': 0}
            )
            if created:
                messages.success(request, f"Access granted to {form.cleaned_data['user'].email}.")
            else:
                messages.warning(request, "User already has access to this course.")
            return redirect('grant_access')
    else:
        form = GrantAccessForm()
        
    return render(request, 'dash/grant_access.html', {'form': form})


@login_required(login_url='login')
def approval_requests(request):
    if request.user.role != 'admin':
        return redirect('student_dashboard')

    approvals = ApprovalRequest.objects.select_related(
        'course', 'module', 'lesson', 'requested_by', 'reviewed_by'
    ).order_by('-created_at')
    return render(request, 'dash/approval_requests.html', {
        'approvals': approvals,
    })


@login_required(login_url='login')
def review_approval_request(request, request_id):
    if request.user.role != 'admin':
        return redirect('student_dashboard')

    approval = get_object_or_404(ApprovalRequest, id=request_id)

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'approve':
            approval.status = ApprovalRequest.STATUS_APPROVED
            approval.reviewed_by = request.user
            approval.reviewed_at = timezone.now()
            approval.save(update_fields=['status', 'reviewed_by', 'reviewed_at', 'updated_at'])
            if approval.action_type == ApprovalRequest.ACTION_COURSE_UPDATE:
                if not approval.course.is_published:
                    approval.course.is_published = True
                    approval.course.save(update_fields=['is_published'])
                messages.success(request, 'Approval request approved and course has been published.')
            elif approval.action_type in [ApprovalRequest.ACTION_MODULE_ADD, ApprovalRequest.ACTION_MODULE_UPDATE] and approval.module:
                approval.module.is_published = True
                approval.module.save(update_fields=['is_published'])
                messages.success(request, 'Module approval request approved and module is now visible.')
            elif approval.action_type in [ApprovalRequest.ACTION_LESSON_ADD, ApprovalRequest.ACTION_LESSON_UPDATE] and approval.lesson:
                approval.lesson.is_published = True
                approval.lesson.save(update_fields=['is_published'])
                messages.success(request, 'Lesson approval request approved and lesson is now visible.')
            else:
                messages.success(request, 'Approval request approved.')
        elif action == 'reject':
            approval.status = ApprovalRequest.STATUS_REJECTED
            approval.reviewed_by = request.user
            approval.reviewed_at = timezone.now()
            approval.save(update_fields=['status', 'reviewed_by', 'reviewed_at', 'updated_at'])
            messages.success(request, 'Approval request rejected. Course remains unpublished until changes are approved.')
        return redirect('approval_requests')

    return render(request, 'dash/review_approval_request.html', {
        'approval': approval,
    })


@login_required(login_url='login')
def edit_course(request, course_id):
    course = get_object_or_404(Course, id=course_id)

    if not _can_edit_course(request.user, course):
        return redirect('student_dashboard')
    
    mode = request.GET.get('mode', 'view')
    is_edit_mode = mode == 'edit'

    if request.method == 'POST':
        form = CourseEditForm(request.POST, request.FILES, instance=course, user=request.user)
        if form.is_valid():
            course = form.save(commit=False)
            if request.user.role != 'admin':
                course.is_published = False
            course.save()
            form.save_m2m()
            if request.user.role != 'admin':
                _create_approval_request(
                    course=course,
                    user=request.user,
                    action_type=ApprovalRequest.ACTION_COURSE_UPDATE,
                    title='Course update approval requested',
                    message=f'{request.user.name} requested approval for changes to {course.title}.',
                )
                messages.warning(request, 'Course changes are saved but will remain unpublished until an admin publishes it.')
            else:
                messages.success(request, "Course updated successfully!")
            return redirect(f"{reverse('edit_course', kwargs={'course_id': course.id})}?mode=edit")
    else:
        form = CourseEditForm(instance=course, user=request.user)

    modules = course.modules.all().prefetch_related('lessons')
    pending_request = None
    if request.user.role == 'admin':
        pending_request = ApprovalRequest.objects.filter(course=course, status=ApprovalRequest.STATUS_PENDING).first()

    return render(request, 'dash/edit_course.html', {
        'form': form,
        'course': course,
        'modules': modules,
        'is_edit_mode': is_edit_mode,
        'pending_request': pending_request,
    })


@login_required(login_url='login')
def notification_settings(request):
    if request.user.role != 'admin':
        return redirect('student_dashboard')

    config = NotificationRuleConfig.get_solo()
    if request.method == 'POST':
        form = NotificationRuleConfigForm(request.POST, config=config)
        if form.is_valid():
            new_rules = {}
            for action in NotificationRuleConfig.ACTIONS:
                new_rules[action] = form.cleaned_data.get(action, [])
            config.rules = new_rules
            config.save(update_fields=['rules', 'updated_at'])
            messages.success(request, 'Notification settings updated.')
            return redirect('notification_settings')
    else:
        form = NotificationRuleConfigForm(config=config)

    return render(request, 'dash/notification_settings.html', {
        'form': form,
        'action_labels': NotificationRuleConfigForm.ACTION_LABELS,
    })


@login_required(login_url='login')
def view_students(request, course_id):
    course = get_object_or_404(Course, id=course_id)

    if not _can_edit_course(request.user, course):
        return redirect('student_dashboard')

    can_manage_enrollment = request.user.role == 'admin'

    if request.method == 'POST' and can_manage_enrollment:
        action = request.POST.get('action')
        if action == 'add':
            form = EnrollmentInlineForm(request.POST)
            if form.is_valid():
                student = form.cleaned_data['student']
                Enrollment.objects.get_or_create(
                    user=student,
                    course=course,
                    defaults={'progress': 0}
                )
                messages.success(request, f"{student.email} enrolled successfully.")
                return redirect('view_students', course_id=course.id)
        elif action == 'remove':
            enrollment_id = request.POST.get('enrollment_id')
            enrollment = get_object_or_404(Enrollment, id=enrollment_id, course=course)
            removed_email = enrollment.user.email
            enrollment.delete()
            messages.success(request, f"{removed_email} removed from course.")
            return redirect('view_students', course_id=course.id)

    enrolled_user_ids = Enrollment.objects.filter(course=course).values_list('user_id', flat=True)
    enrollment_form = EnrollmentInlineForm()
    enrollment_form.fields['student'].queryset = User.objects.filter(role='student').exclude(id__in=enrolled_user_ids)

    # Count all lessons in all modules for this course
    total_lessons = Lesson.objects.filter(module__course=course).count()
    enrollments = Enrollment.objects.filter(course=course, user__role='student').select_related('user').order_by('-enrolled_at')

    enrollment_rows = []
    for enrollment in enrollments:
        completed_lessons = LessonProgress.objects.filter(
            user=enrollment.user,
            course=course,
            is_completed=True,
        ).count()
        enrollment_rows.append({
            'enrollment': enrollment,
            'completed_lessons': completed_lessons,
            'total_lessons': total_lessons,
        })

    return render(request, 'dash/view_students.html', {
        'course': course,
        'enrollment_rows': enrollment_rows,
        'can_manage_enrollment': can_manage_enrollment,
        'enrollment_form': enrollment_form,
    })


@login_required(login_url='login')
def edit_module(request, course_id, module_id):
    course = get_object_or_404(Course, id=course_id)
    module = get_object_or_404(Module, id=module_id, course=course)

    if not _can_edit_course(request.user, course):
        return redirect('student_dashboard')

    if request.method == 'POST':
        form = ModuleEditForm(request.POST, instance=module)
        if form.is_valid():
            updated_module = form.save(commit=False)
            if request.user.role != 'admin':
                updated_module.is_published = False
            updated_module.save()
            if request.user.role != 'admin':
                _create_approval_request(
                    course=course,
                    user=request.user,
                    action_type=ApprovalRequest.ACTION_MODULE_UPDATE,
                    title='Module update approval requested',
                    message=f'{request.user.name} updated module "{updated_module.title}".',
                    module=updated_module,
                )
                messages.warning(request, 'Module updated. It will remain hidden until admin approval.')
            else:
                messages.success(request, 'Module updated successfully!')
            target_url = reverse('course_modules', kwargs={'course_id': course.id})
            _notify_course_update(
                course=course,
                actor=request.user,
                action='module_updated',
                title=f"Module updated in {course.title}",
                message=f"{request.user.name} updated module '{updated_module.title}'. [[target:{target_url}]]",
            )
            return redirect('edit_course', course_id=course.id)
    else:
        form = ModuleEditForm(instance=module)

    return render(request, 'dash/edit_module.html', {
        'course': course,
        'module': module,
        'form': form,
    })


@login_required(login_url='login')
def edit_lesson(request, course_id, module_id, lesson_id):
    course = get_object_or_404(Course, id=course_id)
    module = get_object_or_404(Module, id=module_id, course=course)
    lesson = get_object_or_404(Lesson, id=lesson_id, module=module)

    if not _can_edit_course(request.user, course):
        return redirect('student_dashboard')

    if request.method == 'POST':
        form = LessonEditForm(request.POST, request.FILES, instance=lesson)
        if form.is_valid():
            updated_lesson = form.save(commit=False)
            if request.user.role != 'admin':
                updated_lesson.is_published = False
            updated_lesson.save()
            if request.user.role != 'admin':
                _create_approval_request(
                    course=course,
                    user=request.user,
                    action_type=ApprovalRequest.ACTION_LESSON_UPDATE,
                    title='Lesson update approval requested',
                    message=f'{request.user.name} updated lesson "{updated_lesson.title}".',
                    module=module,
                    lesson=updated_lesson,
                )
                messages.warning(request, 'Lesson updated. It will remain hidden until admin approval.')
            else:
                messages.success(request, 'Lesson updated successfully!')
            target_url = reverse(
                'lesson_view',
                kwargs={'course_id': course.id, 'module_id': module.id, 'lesson_id': lesson.id}
            )
            _notify_course_update(
                course=course,
                actor=request.user,
                action='lesson_updated',
                title=f"Lesson updated in {course.title}",
                message=f"{request.user.name} updated lesson '{updated_lesson.title}'. [[target:{target_url}]]",
            )
            return redirect('edit_course', course_id=course.id)
    else:
        form = LessonEditForm(instance=lesson)

    return render(request, 'dash/edit_lesson.html', {
        'course': course,
        'module': module,
        'lesson': lesson,
        'form': form,
    })


@login_required(login_url='login')
def edit_lesson_quiz(request, course_id, module_id, lesson_id):
    course = get_object_or_404(Course, id=course_id)
    module = get_object_or_404(Module, id=module_id, course=course)
    lesson = get_object_or_404(Lesson, id=lesson_id, module=module)

    if not _can_edit_course(request.user, course):
        return redirect('student_dashboard')

    lesson_quiz = LessonQuiz.objects.filter(lesson=lesson).first()
    if request.method == 'POST':
        form = LessonQuizMetaForm(request.POST, instance=lesson_quiz)
        if form.is_valid():
            quiz = form.save(commit=False)
            quiz.lesson = lesson
            quiz.save()
            messages.success(request, 'Lesson quiz information saved successfully.')
            return redirect('edit_lesson', course_id=course.id, module_id=module.id, lesson_id=lesson.id)
    else:
        form = LessonQuizMetaForm(instance=lesson_quiz)

    return render(request, 'dash/edit_lesson_quiz.html', {
        'course': course,
        'module': module,
        'lesson': lesson,
        'lesson_quiz': lesson_quiz,
        'form': form,
    })


@login_required(login_url='login')
@require_http_methods(['POST'])
def delete_lesson_quiz(request, course_id, module_id, lesson_id):
    course = get_object_or_404(Course, id=course_id)
    module = get_object_or_404(Module, id=module_id, course=course)
    lesson = get_object_or_404(Lesson, id=lesson_id, module=module)

    if not _can_edit_course(request.user, course):
        return redirect('student_dashboard')

    lesson_quiz = LessonQuiz.objects.filter(lesson=lesson).first()
    if lesson_quiz:
        lesson_quiz.delete()
        if lesson.content_type == 'quiz':
            lesson.content_type = 'text'
            lesson.save(update_fields=['content_type'])
        messages.success(request, 'Quiz deleted successfully.')
    else:
        messages.warning(request, 'No quiz was found to delete.')

    return redirect('edit_lesson', course_id=course.id, module_id=module.id, lesson_id=lesson.id)


@login_required(login_url='login')
def add_quiz_lesson(request, course_id, module_id):
    course = get_object_or_404(Course, id=course_id)
    module = get_object_or_404(Module, id=module_id, course=course)

    if not _can_edit_course(request.user, course):
        return redirect('student_dashboard')

    last_order = module.lessons.aggregate(max_order=Max('order_index'))['max_order'] or 0
    lesson = Lesson.objects.create(
        module=module,
        course=course,
        title='New Quiz Lesson',
        content_type='quiz',
        description='Quiz lesson',
        duration=0,
        order_index=last_order + 1,
        is_published=(request.user.role == 'admin')
    )
    LessonQuiz.objects.create(lesson=lesson, title=f'{lesson.title} Quiz', quiz_type='mcq')

    if request.user.role != 'admin':
        _create_approval_request(
            course=course,
            user=request.user,
            action_type=ApprovalRequest.ACTION_LESSON_ADD,
            title='New quiz lesson approval requested',
            message=f'{request.user.name} added a quiz lesson "{lesson.title}" in module "{module.title}".',
            module=module,
            lesson=lesson,
        )
        messages.warning(request, 'Quiz lesson added. It will remain hidden until admin approval.')
    else:
        messages.success(request, 'Quiz lesson created successfully.')

    return redirect('edit_lesson_quiz', course_id=course.id, module_id=module.id, lesson_id=lesson.id)


@login_required(login_url='login')
@require_http_methods(['POST'])
def add_quiz_question(request, course_id, module_id, lesson_id):
    course = get_object_or_404(Course, id=course_id)
    module = get_object_or_404(Module, id=module_id, course=course)
    lesson = get_object_or_404(Lesson, id=lesson_id, module=module)

    if not _can_edit_course(request.user, course):
        return JsonResponse({'error': 'Unauthorized'}, status=403)

    lesson_quiz = get_object_or_404(LessonQuiz, lesson=lesson)
    payload = json.loads(request.body.decode('utf-8')) if request.content_type and request.content_type.startswith('application/json') else request.POST
    form = QuizQuestionForm(payload)
    if form.is_valid():
        question = form.save(commit=False)
        question.quiz = lesson_quiz
        question.save()
        form._save_choices(question)
        return JsonResponse({
            'success': True,
            'question': {
                'id': question.id,
                'text': question.text,
                'question_type': question.question_type,
                'order_index': question.order_index,
                'expected_answer': question.expected_answer,
                'choices': [
                    {'id': c.id, 'text': c.text, 'is_correct': c.is_correct}
                    for c in question.choices.all().order_by('order_index')
                ],
            }
        })
    return JsonResponse({'success': False, 'errors': form.errors}, status=400)


@login_required(login_url='login')
def update_quiz_question(request, course_id, module_id, lesson_id, question_id):
    course = get_object_or_404(Course, id=course_id)
    module = get_object_or_404(Module, id=module_id, course=course)
    lesson = get_object_or_404(Lesson, id=lesson_id, module=module)
    question = get_object_or_404(QuizQuestion, id=question_id, quiz__lesson=lesson)

    if not _can_edit_course(request.user, course):
        return JsonResponse({'error': 'Unauthorized'}, status=403)

    if request.method == 'GET':
        return JsonResponse({
            'id': question.id,
            'text': question.text,
            'question_type': question.question_type,
            'order_index': question.order_index,
            'expected_answer': question.expected_answer,
            'choices_text': '\n'.join([('*' if choice.is_correct else '') + choice.text for choice in question.choices.all().order_by('order_index')]),
            'choices': [
                {'id': choice.id, 'text': choice.text, 'is_correct': choice.is_correct}
                for choice in question.choices.all().order_by('order_index')
            ],
        })

    payload = json.loads(request.body.decode('utf-8')) if request.content_type and request.content_type.startswith('application/json') else request.POST
    form = QuizQuestionForm(payload, instance=question)
    if form.is_valid():
        updated_question = form.save(commit=False)
        updated_question.quiz = question.quiz
        updated_question.save()
        form._save_choices(updated_question)
        return JsonResponse({'success': True})

    return JsonResponse({'success': False, 'errors': form.errors}, status=400)


@login_required(login_url='login')
@require_http_methods(['POST'])
def delete_quiz_question(request, course_id, module_id, lesson_id, question_id):
    course = get_object_or_404(Course, id=course_id)
    module = get_object_or_404(Module, id=module_id, course=course)
    lesson = get_object_or_404(Lesson, id=lesson_id, module=module)
    question = get_object_or_404(QuizQuestion, id=question_id, quiz__lesson=lesson)

    if not _can_edit_course(request.user, course):
        return JsonResponse({'error': 'Unauthorized'}, status=403)

    question.delete()
    return JsonResponse({'success': True})


@login_required(login_url='login')
@require_http_methods(['POST'])
def delete_module(request, course_id, module_id):
    course = get_object_or_404(Course, id=course_id)
    module = get_object_or_404(Module, id=module_id, course=course)

    if not _can_edit_course(request.user, course):
        return redirect('student_dashboard')

    module_title = module.title
    module.delete()
    messages.success(request, f'Module "{module_title}" and its lessons were deleted successfully.')
    return redirect('edit_course', course_id=course.id)


@login_required(login_url='login')
@require_http_methods(['POST'])
def delete_lesson(request, course_id, module_id, lesson_id):
    course = get_object_or_404(Course, id=course_id)
    module = get_object_or_404(Module, id=module_id, course=course)
    lesson = get_object_or_404(Lesson, id=lesson_id, module=module)

    if not _can_edit_course(request.user, course):
        return redirect('student_dashboard')

    lesson_title = lesson.title
    lesson.delete()
    messages.success(request, f'Lesson "{lesson_title}" was deleted successfully.')
    return redirect('edit_course', course_id=course.id)


@login_required(login_url='login')
def view_all_users(request):
    if request.user.role != 'admin':
        return redirect('student_dashboard')
    
    users = User.objects.all().order_by('-created_at')
    paginator = Paginator(users, 20)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'dash/view_all_users.html', {'page_obj': page_obj, 'total_users': users.count()})


@login_required(login_url='login')
def search_users(request):
    """AJAX endpoint for user search"""
    if request.user.role != 'admin':
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    query = request.GET.get('q', '').strip()
    sort_by = request.GET.get('sort_by', '-created_at')
    
    if not query or len(query) < 2:
        return JsonResponse({'users': [], 'count': 0})
    
    users = User.objects.filter(
        name__icontains=query
    ) | User.objects.filter(
        email__icontains=query
    ) | User.objects.filter(
        username__icontains=query
    )
    
    users = users.order_by(sort_by)[:50]  # Limit to 50 results
    
    user_list = []
    for user in users:
        user_list.append({
            'id': str(user.id),
            'name': user.name,
            'email': user.email,
            'username': user.username,
            'role': user.role,
            'verified': user.email_verified,
        })
    
    return JsonResponse({'users': user_list, 'count': len(user_list)})


@login_required(login_url='login')
def get_sorted_users(request):
    """AJAX endpoint for sorted users list"""
    if request.user.role != 'admin':
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    sort_by = request.GET.get('sort_by', '-created_at')
    
    # Validate sort_by to prevent SQL injection
    valid_sorts = ['name', '-name', 'email', '-email', 'role', '-role', 'created_at', '-created_at']
    if sort_by not in valid_sorts:
        sort_by = '-created_at'
    
    page_number = request.GET.get('page', 1)
    paginator = Paginator(User.objects.all().order_by(sort_by), 20)
    page_obj = paginator.get_page(page_number)
    
    user_list = []
    for user in page_obj:
        user_list.append({
            'id': str(user.id),
            'name': user.name,
            'email': user.email,
            'username': user.username,
            'role': user.role,
            'verified': user.email_verified,
        })
    
    return JsonResponse({
        'users': user_list,
        'count': len(user_list),
        'total_count': paginator.count,
        'page': page_obj.number,
        'num_pages': paginator.num_pages,
        'has_next': page_obj.has_next(),
        'has_previous': page_obj.has_previous(),
        'current_sort': sort_by
    })


@login_required(login_url='login')
def edit_user(request, user_id):
    """Edit individual user details and permissions"""
    if request.user.role != 'admin':
        return redirect('student_dashboard')
    
    target_user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        form = UserEditForm(request.POST, request.FILES, instance=target_user)
        if form.is_valid():
            form.save()
            messages.success(request, f"User {target_user.email} updated successfully!")
            return redirect('view_all_users')
    else:
        form = UserEditForm(instance=target_user)
    
    return render(request, 'dash/edit_user.html', {
        'form': form,
        'target_user': target_user,
    })


@login_required(login_url='login')
def add_user(request):
    if request.user.role != 'admin':
        return redirect('student_dashboard')

    if request.method == 'POST':
        form = UserCreateForm(request.POST, request.FILES)
        if form.is_valid():
            created_user = form.save()
            messages.success(request, f"User {created_user.email} created successfully!")
            return redirect('view_all_users')
    else:
        form = UserCreateForm()

    return render(request, 'dash/add_user.html', {
        'form': form,
    })


@login_required(login_url='login')
def delete_user(request, user_id):
    if request.user.role != 'admin':
        return redirect('student_dashboard')

    if request.method != 'POST':
        return redirect('edit_user', user_id=user_id)

    target_user = get_object_or_404(User, id=user_id)

    if target_user.id == request.user.id:
        messages.error(request, 'You cannot delete your own account.')
        return redirect('edit_user', user_id=user_id)

    deleted_email = target_user.email
    target_user.delete()
    messages.success(
        request,
        f'User {deleted_email} and related records have been deleted permanently.'
    )
    return redirect('view_all_users')


@login_required(login_url='login')
def quiz_results(request, attempt_id):
    """Show detailed quiz results"""
    attempt = get_object_or_404(LessonQuizAttempt, id=attempt_id)
    
    # Check if user can view this result
    if attempt.user != request.user and request.user.role not in ['admin', 'instructor']:
        return redirect('login')
    
    course = attempt.lesson.module.course if attempt.lesson.module else attempt.lesson.course
    
    # Get all answers for this attempt
    answers = attempt.answers.select_related('question', 'selected_choice').all()
    
    context = {
        'attempt': attempt,
        'course': course,
        'lesson': attempt.lesson,
        'answers': answers,
        'show_correct_answers': attempt.is_passed or (attempt.attempt_number <= 3),
    }
    return render(request, 'dash/quiz_results.html', context)


@login_required(login_url='login')
def quiz_history(request, course_id):
    """Show all quiz attempts for a course"""
    course = get_object_or_404(Course, id=course_id)
    
    # Check enrollment
    is_enrolled = Enrollment.objects.filter(user=request.user, course=course).exists()
    is_instructor = course.instructor_id == request.user.id or course.additional_instructors.filter(id=request.user.id).exists()
    
    if not (is_enrolled or is_instructor or request.user.role == 'admin'):
        return redirect('login')
    
    # Get all attempts grouped by lesson
    attempts = LessonQuizAttempt.objects.filter(
        user=request.user, 
        quiz__lesson__module__course=course
    ).select_related('quiz__lesson', 'quiz').order_by('-submitted_at')
    
    # Group by lesson
    lessons_with_quizzes = {}
    for attempt in attempts:
        lesson_id = attempt.lesson.id
        if lesson_id not in lessons_with_quizzes:
            lessons_with_quizzes[lesson_id] = {
                'lesson': attempt.lesson,
                'attempts': [],
            }
        lessons_with_quizzes[lesson_id]['attempts'].append(attempt)
    
    context = {
        'course': course,
        'lessons_with_quizzes': lessons_with_quizzes.values(),
    }
    return render(request, 'dash/quiz_history.html', context)
