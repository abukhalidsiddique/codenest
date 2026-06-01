from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from course.models import Course, Module, Lesson, LessonQuiz, QuizQuestion, QuizChoice
from enrollment.models import Enrollment
from .models import NotificationRuleConfig

User = get_user_model()

class PermissionForm(forms.ModelForm):
    role = forms.ChoiceField(choices=[
        ('viewer', 'Viewer'),
        ('student', 'Student'),
        ('instructor', 'Instructor'),
        ('admin', 'Admin')
    ], widget=forms.Select(attrs={'class': 'form-control'}))

    class Meta:
        model = User
        fields = ['role']

class GrantAccessForm(forms.ModelForm):
    user = forms.ModelChoiceField(queryset=User.objects.all(), widget=forms.Select(attrs={'class': 'form-control'}))
    course = forms.ModelChoiceField(queryset=Course.objects.all(), widget=forms.Select(attrs={'class': 'form-control'}))

    class Meta:
        model = Enrollment
        fields = ['user', 'course']

class CourseEditForm(forms.ModelForm):
    additional_instructors = forms.ModelMultipleChoiceField(
        queryset=User.objects.filter(role='instructor'),
        required=False,
        widget=forms.SelectMultiple(attrs={'class': 'form-control'})
    )

    class Meta:
        model = Course
        fields = ['title', 'instructor', 'additional_instructors', 'category', 'duration', 'price', 'is_published', 'description']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'instructor': forms.Select(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'duration': forms.NumberInput(attrs={'class': 'form-control'}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'is_published': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        self.fields['instructor'].queryset = User.objects.filter(role='instructor')

        if self.user and self.user.role != 'admin':
            self.fields.pop('instructor', None)
            self.fields.pop('additional_instructors', None)
            self.fields.pop('is_published', None)

    def save(self, commit=True):
        course = super().save(commit=False)
        if self.user and self.user.role != 'admin':
            course.is_published = False
        if commit:
            course.save()
            if hasattr(self, 'save_m2m'):
                self.save_m2m()
        return course


class EnrollmentInlineForm(forms.Form):
    student = forms.ModelChoiceField(
        queryset=User.objects.filter(role='student'),
        widget=forms.Select(attrs={'class': 'form-control'})
    )


class ModuleEditForm(forms.ModelForm):
    class Meta:
        model = Module
        fields = ['title', 'order_index']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'order_index': forms.NumberInput(attrs={'class': 'form-control'}),
        }


class LessonEditForm(forms.ModelForm):
    class Meta:
        model = Lesson
        fields = ['title', 'content_type', 'content_url', 'content_text', 'video_file', 'description', 'duration', 'order_index']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'content_type': forms.Select(attrs={'class': 'form-control', 'id': 'content-type-select'}),
            'content_url': forms.Textarea(attrs={
                'class': 'form-control content-field',
                'rows': 3,
                'placeholder': 'Paste YouTube embed code (for YouTube) or URL (for PDF)',
                'id': 'content-url-field'
            }),
            'content_text': forms.Textarea(attrs={
                'class': 'form-control content-field',
                'rows': 4,
                'placeholder': 'Enter text content here...',
                'id': 'content-text-field'
            }),
            'video_file': forms.ClearableFileInput(attrs={'class': 'form-control content-field', 'id': 'video-file-field'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Lesson description'}),
            'duration': forms.NumberInput(attrs={'class': 'form-control'}),
            'order_index': forms.NumberInput(attrs={'class': 'form-control'}),
        }

class LessonQuizMetaForm(forms.ModelForm):
    class Meta:
        model = LessonQuiz
        fields = ['title', 'quiz_type', 'max_questions']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'quiz_type': forms.Select(attrs={'class': 'form-control'}),
            'max_questions': forms.NumberInput(attrs={'class': 'form-control'}),
        }

class QuizQuestionForm(forms.ModelForm):
    choices_text = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Enter one choice per line. Prefix correct choice with *.'
        }),
        help_text='For MCQ questions, put one choice per line. Prefix the correct choice with *.',
    )

    class Meta:
        model = QuizQuestion
        fields = ['text', 'order_index', 'question_type', 'expected_answer']
        widgets = {
            'text': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'order_index': forms.NumberInput(attrs={'class': 'form-control'}),
            'question_type': forms.Select(attrs={'class': 'form-control'}),
            'expected_answer': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Expected answer for short answer questions'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.question_type == 'mcq':
            choices = []
            for choice in self.instance.choices.all().order_by('order_index'):
                prefix = '*' if choice.is_correct else ''
                choices.append(f"{prefix}{choice.text}")
            self.fields['choices_text'].initial = '\n'.join(choices)

    def clean(self):
        cleaned = super().clean()
        question_type = cleaned.get('question_type')
        choices_text = cleaned.get('choices_text', '').strip()
        expected_answer = cleaned.get('expected_answer', '').strip()
        if question_type == 'mcq' and not choices_text:
            raise ValidationError('MCQ questions require at least one choice.')
        if question_type == 'short' and not expected_answer:
            raise ValidationError('Short answer questions require an expected answer.')
        return cleaned

    def save(self, commit=True):
        question = super().save(commit=False)
        if commit:
            question.save()
            self._save_choices(question)
        return question

    def _save_choices(self, question):
        if self.cleaned_data.get('question_type') != 'mcq':
            question.choices.all().delete()
            return

        raw_choices = self.cleaned_data.get('choices_text', '').splitlines()
        question.choices.all().delete()
        order = 1
        for raw_line in raw_choices:
            line = raw_line.strip()
            if not line:
                continue
            is_correct = line.startswith('*')
            text = line[1:].strip() if is_correct else line
            if not text:
                continue
            QuizChoice.objects.create(
                question=question,
                text=text,
                is_correct=is_correct,
                order_index=order,
            )
            order += 1

class LessonQuizForm(forms.Form):
    def __init__(self, quiz, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.quiz = quiz
        for question in quiz.questions.all().order_by('order_index'):
            field_name = f'question_{question.id}'
            label = question.text
            if question.question_type == 'mcq':
                choices = [(str(choice.id), choice.text) for choice in question.choices.all().order_by('order_index')]
                self.fields[field_name] = forms.ChoiceField(
                    label=label,
                    choices=choices,
                    widget=forms.RadioSelect,
                    required=True,
                )
            else:
                self.fields[field_name] = forms.CharField(
                    label=label,
                    widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
                    required=True,
                )

class UserBaseAdminForm(forms.ModelForm):
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'autocomplete': 'new-password'}),
        help_text='Leave empty to keep current password.'
    )

    class Meta:
        model = User
        fields = [
            'name',
            'email',
            'username',
            'profile_image',
            'phone',
            'role',
            'is_active',
            'is_staff',
            'email_verified',
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'profile_image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'role': forms.Select(attrs={'class': 'form-control'}, choices=[
                ('viewer', 'Viewer'),
                ('student', 'Student'),
                ('instructor', 'Instructor'),
                ('admin', 'Admin')
            ]),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_staff': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'email_verified': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        password = self.cleaned_data.get('password')
        if password:
            user.set_password(password)
        if commit:
            user.save()
        return user


class UserCreateForm(UserBaseAdminForm):
    password = forms.CharField(
        required=True,
        min_length=8,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'autocomplete': 'new-password'}),
        help_text='Minimum 8 characters.'
    )

    def clean_password(self):
        password = self.cleaned_data.get('password')
        if not password or len(password) < 8:
            raise ValidationError('Password must be at least 8 characters long.')
        return password


class UserEditForm(UserBaseAdminForm):
    class Meta:
        model = User
        fields = UserBaseAdminForm.Meta.fields
        widgets = UserBaseAdminForm.Meta.widgets


class NotificationRuleConfigForm(forms.Form):
    GROUP_CHOICES = [
        ('students', 'Students'),
        ('instructors', 'Instructors'),
        ('admins', 'Admins'),
    ]

    comment_created = forms.MultipleChoiceField(choices=GROUP_CHOICES, required=False, widget=forms.CheckboxSelectMultiple)
    reply_created = forms.MultipleChoiceField(choices=GROUP_CHOICES, required=False, widget=forms.CheckboxSelectMultiple)
    mention = forms.MultipleChoiceField(choices=GROUP_CHOICES, required=False, widget=forms.CheckboxSelectMultiple)
    module_added = forms.MultipleChoiceField(choices=GROUP_CHOICES, required=False, widget=forms.CheckboxSelectMultiple)
    module_updated = forms.MultipleChoiceField(choices=GROUP_CHOICES, required=False, widget=forms.CheckboxSelectMultiple)
    lesson_added = forms.MultipleChoiceField(choices=GROUP_CHOICES, required=False, widget=forms.CheckboxSelectMultiple)
    lesson_updated = forms.MultipleChoiceField(choices=GROUP_CHOICES, required=False, widget=forms.CheckboxSelectMultiple)
    notice_posted = forms.MultipleChoiceField(choices=GROUP_CHOICES, required=False, widget=forms.CheckboxSelectMultiple)

    ACTION_LABELS = {
        'comment_created': 'New Comment',
        'reply_created': 'New Reply',
        'mention': 'Mentions (@)',
        'module_added': 'Module Added',
        'module_updated': 'Module Updated',
        'lesson_added': 'Lesson Added',
        'lesson_updated': 'Lesson Updated',
        'notice_posted': 'Course Notice Posted',
    }

    def __init__(self, *args, **kwargs):
        config = kwargs.pop('config', None)
        super().__init__(*args, **kwargs)
        for action, label in self.ACTION_LABELS.items():
            self.fields[action].label = label
        if config:
            rules = config.rules or NotificationRuleConfig.default_rules()
            for action in NotificationRuleConfig.ACTIONS:
                self.fields[action].initial = rules.get(action, [])
