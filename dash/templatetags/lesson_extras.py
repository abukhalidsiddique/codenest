from django import template

register = template.Library()

@register.filter
def is_completed(lesson, user_id):
    """Check if a lesson is completed by a specific user"""
    if not user_id or not lesson:
        return False
    from dash.models import LessonProgress
    return LessonProgress.objects.filter(
        user_id=user_id,
        lesson=lesson,
        is_completed=True
    ).exists()


@register.filter
def filter_by_status(enrollments, status):
    """Filter enrollments by completion status - status should be 'True' or 'False' string"""
    if status == 'True':
        return enrollments.filter(is_completed=True)
    elif status == 'False':
        return enrollments.filter(is_completed=False)
    return enrollments


@register.filter
def count_correct(answers):
    """Count correct answers from a queryset"""
    if not answers:
        return 0
    return sum(1 for answer in answers if answer.is_correct)
