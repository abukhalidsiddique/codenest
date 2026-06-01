from django import forms
from .models import LessonComment, CommentReply, CourseNotice


class LessonCommentForm(forms.ModelForm):
    """Form for students to comment on lessons"""
    class Meta:
        model = LessonComment
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Add your comment here...',
                'style': 'resize: vertical;'
            })
        }


class CommentReplyForm(forms.ModelForm):
    """Form for instructors/admins to reply to comments"""
    class Meta:
        model = CommentReply
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Write your reply...',
                'style': 'resize: vertical;'
            })
        }


class CourseNoticeForm(forms.ModelForm):
    """Form for instructors/admins to post course notices"""
    class Meta:
        model = CourseNotice
        fields = ['title', 'content']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Notice title...'
            }),
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Notice content...',
                'style': 'resize: vertical;'
            })
        }
