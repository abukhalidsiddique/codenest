
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import get_user_model
from django.contrib import messages
from django.urls import reverse
from django.utils.crypto import get_random_string
from .password_forms import PasswordResetRequestForm, SetNewPasswordForm
from .utils import send_verification_email

User = get_user_model()

# Store tokens in DB or use a model for production. Here, we use a field on User for demo.

def password_reset_request(request):
    if request.method == 'POST':
        form = PasswordResetRequestForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            try:
                user = User.objects.get(email=email)
                token = get_random_string(32)
                user.password_reset_token = token
                user.save()
                reset_link = request.build_absolute_uri(
                    reverse('password_reset_confirm', kwargs={'token': token})
                )
                send_verification_email(email, reset_link)
                messages.success(request, 'Password reset link sent to your email.')
                return redirect('login')
            except User.DoesNotExist:
                form.add_error('email', 'No user found with this email.')
    else:
        form = PasswordResetRequestForm()
    return render(request, 'accounts/password_reset_request.html', {'form': form})

def password_reset_confirm(request, token):
    user = get_object_or_404(User, password_reset_token=token)
    if request.method == 'POST':
        form = SetNewPasswordForm(request.POST)
        if form.is_valid():
            user.set_password(form.cleaned_data['new_password1'])
            user.password_reset_token = None
            user.save()
            messages.success(request, 'Password reset successful. You can now login.')
            return redirect('login')
    else:
        form = SetNewPasswordForm()
    return render(request, 'accounts/password_reset_confirm.html', {'form': form})
