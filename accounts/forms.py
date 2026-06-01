"""
Account forms for registration, login, and profile update.
"""
from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
import re

User = get_user_model()


class RegistrationForm(UserCreationForm):
    ROLE_CHOICES = [
        ('student', 'Student'),
        ('instructor', 'Instructor'),
        ('admin', 'Admin'),
    ]
    
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Email Address'
        })
    )
    name = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Full Name'
        })
    )
    username = forms.CharField(
        max_length=50,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Username'
        })
    )
    role = forms.ChoiceField(
        choices=ROLE_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-control',
            'id': 'role'
        }),
        label='Sign up as'
    )
    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Password'
        })
    )
    password2 = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirm Password'
        })
    )

    class Meta:
        model = User
        fields = ('email', 'name', 'username', 'role', 'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise ValidationError("This email is already registered.")
        return email

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if User.objects.filter(username=username).exists():
            raise ValidationError("This username is already taken.")
        return username

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_active = False
        user.role = self.cleaned_data.get('role', 'student')
        user.generate_verification_token()
        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    ROLE_CHOICES = [
        ('student', 'Student'),
        ('admin', 'Admin'),
        ('instructor', 'Instructor'),
    ]
    role = forms.ChoiceField(
        choices=ROLE_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-control',
            'id': 'role'
        })
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Email Address'
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Password'
        })
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._user = None

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get('email')
        password = cleaned_data.get('password')

        if not email or not password:
            return cleaned_data

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            self.add_error('email', 'No account found with this email address.')
            return cleaned_data

        if not user.email_verified:
            self.add_error('email', 'Your email is not verified yet. Please verify your email first.')
            return cleaned_data

        if not user.is_active:
            self.add_error('email', 'Your account is inactive. Please contact support or verify your account.')
            return cleaned_data

        authenticated_user = authenticate(email=email, password=password)
        if authenticated_user is None:
            self.add_error('password', 'Incorrect password. Please try again.')
            return cleaned_data

        self._user = authenticated_user
        return cleaned_data

    def get_user(self):
        return self._user


class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('name', 'username', 'phone', 'profile_image')
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def clean_name(self):
        name = (self.cleaned_data.get('name') or '').strip()
        if len(name) < 2:
            raise ValidationError('Full name must be at least 2 characters.')
        return name

    def clean_username(self):
        username = (self.cleaned_data.get('username') or '').strip()
        if len(username) < 3:
            raise ValidationError('Username must be at least 3 characters.')

        existing = User.objects.filter(username__iexact=username)
        if self.instance and self.instance.pk:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise ValidationError('This username is already taken.')
        return username

    def clean_phone(self):
        phone = (self.cleaned_data.get('phone') or '').strip()
        if not phone:
            return phone
        if not re.fullmatch(r'[\d+\-\s()]{7,20}', phone):
            raise ValidationError('Enter a valid phone number.')
        return phone


class InstructorCertificateForm(forms.ModelForm):
    class Meta:
        from .models import InstructorCertificate
        model = InstructorCertificate
        fields = ('title', 'issuing_organization', 'issue_date', 'expiration_date', 'credential_url')
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Certificate Title'}),
            'issuing_organization': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Organization Name'}),
            'issue_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'expiration_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'credential_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'Certificate URL (optional)'}),
        }


class InstructorExperienceForm(forms.ModelForm):
    class Meta:
        from .models import InstructorExperience
        model = InstructorExperience
        fields = ('job_title', 'company', 'employment_type', 'start_date', 'end_date', 'current', 'description')
        widgets = {
            'job_title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Job Title'}),
            'company': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Company Name'}),
            'employment_type': forms.Select(attrs={'class': 'form-control'}),
            'start_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'end_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'current': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'placeholder': 'Job Description (optional)', 'rows': 3}),
        }


class InstructorEducationForm(forms.ModelForm):
    class Meta:
        from .models import InstructorEducation
        model = InstructorEducation
        fields = ('school', 'degree', 'field_of_study', 'start_date', 'end_date', 'grade', 'activities', 'description')
        widgets = {
            'school': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'School/University'}),
            'degree': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Degree'}),
            'field_of_study': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Field of Study'}),
            'start_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'end_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'grade': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'GPA or Grade (optional)'}),
            'activities': forms.Textarea(attrs={'class': 'form-control', 'placeholder': 'Activities and Societies (optional)', 'rows': 2}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'placeholder': 'Additional Description (optional)', 'rows': 3}),
        }
