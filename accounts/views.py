from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.http import HttpResponse
from django.utils import timezone
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from io import BytesIO
from .utils import send_verification_email
from django.urls import reverse
from .forms import LoginForm, RegistrationForm, ProfileUpdateForm
from .models import StudentCertificate

User = get_user_model()


# Public instructor detail view
def instructor_detail(request, instructor_id):
    instructor = get_object_or_404(User, id=instructor_id, role='instructor')
    # Get only published courses taught by this instructor
    from course.models import Course
    courses = Course.objects.filter(instructor=instructor, is_published=True)
    context = {
        'instructor': instructor,
        'courses': courses,
    }
    return render(request, 'accounts/instructor_detail.html', context)

@require_http_methods(["GET", "POST"])
def login_view(request):
    if request.user.is_authenticated:
        return redirect('student_dashboard')
    
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            if form.cleaned_data['role'] == 'admin' and form.get_user().role == 'admin':
                login(request, form.get_user())
                messages.success(request, 'Logged in successfully!')
                return redirect('student_dashboard')
            elif form.cleaned_data['role'] == 'instructor' and form.get_user().role == 'instructor':
                login(request, form.get_user())
                messages.success(request, 'Logged in successfully!')
                return redirect('student_dashboard')
            elif form.cleaned_data['role'] == 'student' and form.get_user().role == 'student':
                login(request, form.get_user())
                messages.success(request, 'Logged in successfully!')
                return redirect('student_dashboard')
            else:
                form.add_error('role', 'Invalid role selected.')
    else:
        form = LoginForm()
    
    return render(request, 'accounts/login.html', {'form': form})


@require_http_methods(["GET", "POST"])
def register_view(request):
    if request.user.is_authenticated:
        return redirect('student_dashboard')
    
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.save()
            
            verification_link = request.build_absolute_uri(
                reverse('verify_email', kwargs={'token': user.email_verification_token})
            )
            
            send_verification_email(user.email, verification_link)
            
            return render(request, 'accounts/registration_success.html', {'email': user.email})
    else:
        form = RegistrationForm()
    
    return render(request, 'accounts/register.html', {'form': form})


@require_http_methods(["GET"])
def verify_email(request, token):
    try:
        user = User.objects.get(email_verification_token=token)
        if user.email_verified:
            messages.warning(request, 'Email already verified.')
            return redirect('login')
        
        user.email_verified = True
        user.is_active = True
        user.email_verification_token = None
        user.save()
        
        messages.success(request, 'Email verified successfully! You can now login.')
        return redirect('login')
    except User.DoesNotExist:
        messages.error(request, 'Invalid verification token.')
        return redirect('register')


@require_http_methods(["POST"])
def logout_view(request):
    logout(request)
    messages.success(request, 'Logged out successfully!')
    return redirect('home')

@login_required(login_url='login')
def profile_view(request):
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully.')
            return redirect('profile')
    else:
        form = ProfileUpdateForm(instance=request.user)

    context = {
        'form': form,
    }
    return render(request, 'accounts/profile.html', context)


# ===== INSTRUCTOR DETAILS MANAGEMENT =====

@login_required(login_url='login')
def instructor_profile_edit(request):
    """Edit instructor profile - redirects to instructor details page"""
    if request.user.role != 'instructor':
        messages.error(request, 'You must be an instructor to access this page.')
        return redirect('profile')
    
    context = {
        'certificates': request.user.certificates.all(),
        'experiences': request.user.experiences.all(),
        'educations': request.user.educations.all(),
    }
    return render(request, 'accounts/instructor_profile_edit.html', context)


# Certificate Management
@login_required(login_url='login')
@require_http_methods(["GET", "POST"])
def add_certificate(request):
    if request.user.role != 'instructor':
        messages.error(request, 'You must be an instructor to access this page.')
        return redirect('profile')
    
    if request.method == 'POST':
        from .forms import InstructorCertificateForm
        form = InstructorCertificateForm(request.POST)
        if form.is_valid():
            certificate = form.save(commit=False)
            certificate.instructor = request.user
            certificate.save()
            messages.success(request, 'Certificate added successfully.')
            return redirect('instructor_profile_edit')
    else:
        from .forms import InstructorCertificateForm
        form = InstructorCertificateForm()
    
    return render(request, 'accounts/add_certificate.html', {'form': form})


@login_required(login_url='login')
@require_http_methods(["GET", "POST"])
def edit_certificate(request, certificate_id):
    from .models import InstructorCertificate
    certificate = get_object_or_404(InstructorCertificate, id=certificate_id)
    
    if certificate.instructor != request.user:
        messages.error(request, 'You do not have permission to edit this certificate.')
        return redirect('instructor_profile_edit')
    
    if request.method == 'POST':
        from .forms import InstructorCertificateForm
        form = InstructorCertificateForm(request.POST, instance=certificate)
        if form.is_valid():
            form.save()
            messages.success(request, 'Certificate updated successfully.')
            return redirect('instructor_profile_edit')
    else:
        from .forms import InstructorCertificateForm
        form = InstructorCertificateForm(instance=certificate)
    
    return render(request, 'accounts/edit_certificate.html', {'form': form, 'certificate': certificate})


@login_required(login_url='login')
@require_http_methods(["POST"])
def delete_certificate(request, certificate_id):
    from .models import InstructorCertificate
    certificate = get_object_or_404(InstructorCertificate, id=certificate_id)
    
    if certificate.instructor != request.user:
        messages.error(request, 'You do not have permission to delete this certificate.')
        return redirect('instructor_profile_edit')
    
    certificate.delete()
    messages.success(request, 'Certificate deleted successfully.')
    return redirect('instructor_profile_edit')


# Experience Management
@login_required(login_url='login')
@require_http_methods(["GET", "POST"])
def add_experience(request):
    if request.user.role != 'instructor':
        messages.error(request, 'You must be an instructor to access this page.')
        return redirect('profile')
    
    if request.method == 'POST':
        from .forms import InstructorExperienceForm
        form = InstructorExperienceForm(request.POST)
        if form.is_valid():
            experience = form.save(commit=False)
            experience.instructor = request.user
            experience.save()
            messages.success(request, 'Experience added successfully.')
            return redirect('instructor_profile_edit')
    else:
        from .forms import InstructorExperienceForm
        form = InstructorExperienceForm()
    
    return render(request, 'accounts/add_experience.html', {'form': form})


@login_required(login_url='login')
@require_http_methods(["GET", "POST"])
def edit_experience(request, experience_id):
    from .models import InstructorExperience
    experience = get_object_or_404(InstructorExperience, id=experience_id)
    
    if experience.instructor != request.user:
        messages.error(request, 'You do not have permission to edit this experience.')
        return redirect('instructor_profile_edit')
    
    if request.method == 'POST':
        from .forms import InstructorExperienceForm
        form = InstructorExperienceForm(request.POST, instance=experience)
        if form.is_valid():
            form.save()
            messages.success(request, 'Experience updated successfully.')
            return redirect('instructor_profile_edit')
    else:
        from .forms import InstructorExperienceForm
        form = InstructorExperienceForm(instance=experience)
    
    return render(request, 'accounts/edit_experience.html', {'form': form, 'experience': experience})


@login_required(login_url='login')
@require_http_methods(["POST"])
def delete_experience(request, experience_id):
    from .models import InstructorExperience
    experience = get_object_or_404(InstructorExperience, id=experience_id)
    
    if experience.instructor != request.user:
        messages.error(request, 'You do not have permission to delete this experience.')
        return redirect('instructor_profile_edit')
    
    experience.delete()
    messages.success(request, 'Experience deleted successfully.')
    return redirect('instructor_profile_edit')


# Education Management
@login_required(login_url='login')
@require_http_methods(["GET", "POST"])
def add_education(request):
    if request.user.role != 'instructor':
        messages.error(request, 'You must be an instructor to access this page.')
        return redirect('profile')
    
    if request.method == 'POST':
        from .forms import InstructorEducationForm
        form = InstructorEducationForm(request.POST)
        if form.is_valid():
            education = form.save(commit=False)
            education.instructor = request.user
            education.save()
            messages.success(request, 'Education added successfully.')
            return redirect('instructor_profile_edit')
    else:
        from .forms import InstructorEducationForm
        form = InstructorEducationForm()
    
    return render(request, 'accounts/add_education.html', {'form': form})


@login_required(login_url='login')
@require_http_methods(["GET", "POST"])
def edit_education(request, education_id):
    from .models import InstructorEducation
    education = get_object_or_404(InstructorEducation, id=education_id)
    
    if education.instructor != request.user:
        messages.error(request, 'You do not have permission to edit this education.')
        return redirect('instructor_profile_edit')
    
    if request.method == 'POST':
        from .forms import InstructorEducationForm
        form = InstructorEducationForm(request.POST, instance=education)
        if form.is_valid():
            form.save()
            messages.success(request, 'Education updated successfully.')
            return redirect('instructor_profile_edit')
    else:
        from .forms import InstructorEducationForm
        form = InstructorEducationForm(instance=education)
    
    return render(request, 'accounts/edit_education.html', {'form': form, 'education': education})


@login_required(login_url='login')
@require_http_methods(["POST"])
def delete_education(request, education_id):
    from .models import InstructorEducation
    education = get_object_or_404(InstructorEducation, id=education_id)
    
    if education.instructor != request.user:
        messages.error(request, 'You do not have permission to delete this education.')
        return redirect('instructor_profile_edit')
    
    education.delete()
    messages.success(request, 'Education deleted successfully.')
    return redirect('instructor_profile_edit')


# ===== CERTIFICATE GENERATION =====

@login_required(login_url='login')
def view_certificate(request, certificate_id):
    """View certificate in browser before downloading"""
    certificate = get_object_or_404(StudentCertificate, id=certificate_id, student=request.user)
    
    context = {
        'certificate': certificate,
        'course': certificate.course,
        'student': certificate.student,
        'instructor': certificate.course.instructor,
    }
    return render(request, 'accounts/certificate_view.html', context)


@login_required(login_url='login')
def download_certificate(request, certificate_id):
    """Generate and download PDF certificate"""
    certificate = get_object_or_404(StudentCertificate, id=certificate_id, student=request.user)
    
    # Create PDF
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    
    # Add logo
    p.setFont("Helvetica-Bold", 24)
    p.setFillColor(colors.darkgreen)
    p.drawCentredString(width/2, height-80, "CodeNest")
    
    # Border
    p.setStrokeColor(colors.darkgreen)
    p.setLineWidth(3)
    p.rect(30, 30, width-60, height-60)
    
    # Inner border
    p.setStrokeColor(colors.goldenrod)
    p.setLineWidth(1)
    p.rect(40, 40, width-80, height-80)
    
    # Title
    p.setFont("Helvetica-Bold", 28)
    p.setFillColor(colors.darkgreen)
    p.drawCentredString(width/2, height-150, "Certificate of Completion")
    
    # Subtitle
    p.setFont("Helvetica", 16)
    p.setFillColor(colors.black)
    p.drawCentredString(width/2, height-200, "This certifies that")
    
    # Student Name
    p.setFont("Helvetica-Bold", 24)
    p.drawCentredString(width/2, height-250, certificate.student.name)
    
    # Course Info
    p.setFont("Helvetica", 16)
    p.drawCentredString(width/2, height-300, "has successfully completed the course")
    
    p.setFont("Helvetica-Bold", 18)
    p.setFillColor(colors.darkblue)
    p.drawCentredString(width/2, height-340, f'"{certificate.course.title}"')
    
    # Lesson Completion Info
    p.setFont("Helvetica", 12)
    p.setFillColor(colors.black)
    p.drawCentredString(width/2, height-380, f"Lessons Completed: {certificate.completed_lessons} out of {certificate.total_lessons}")
    p.drawCentredString(width/2, height-405, f"Month of Completion: {certificate.month} {certificate.year}")
    p.drawCentredString(width/2, height-430, f"Certificate ID: {certificate.certificate_id}")
    
    # Authorized by (Instructor)
    p.setFont("Helvetica-Bold", 11)
    p.drawString(100, height-480, "Authorized by:")
    p.line(100, height-470, 220, height-470)
    p.setFont("Helvetica", 10)
    p.drawString(100, height-495, f"Instructor: {certificate.course.instructor.name}")
    
    # Certified by (CodeNest)
    p.setFont("Helvetica-Bold", 11)
    p.drawString(width-220, height-480, "Certified by:")
    p.line(width-220, height-470, width-100, height-470)
    p.setFont("Helvetica", 10)
    p.drawString(width-220, height-495, "CodeNest")
    
    # Date Issued
    p.setFont("Helvetica-Oblique", 10)
    p.drawCentredString(width/2, 100, f"Issued on: {certificate.issued_at.strftime('%d %B, %Y')}")
    
    p.showPage()
    p.save()
    
    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    filename = f"certificate_{certificate.certificate_id}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
