from django.core.mail import send_mail, EmailMultiAlternatives
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.html import strip_tags

def send_verification_email(email, verification_link):
    subject = 'Verify Your CodeNest Email'
    message = f'''
    Hello,

    Please verify your email by clicking the link below:
    {verification_link}

    If you did not create this account, please ignore this email.

    Best regards,
    CodeNest Team
    '''
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [email],
        fail_silently=True,
    )


def send_order_confirmation_email(request, user, order):
    """Send order confirmation email to user"""
    subject = f'Order Confirmed - CodeNest (#{str(order.id)[:8].upper()})'
    
    # Build absolute URL for dashboard
    dashboard_url = request.build_absolute_uri('/dashboard/')
    
    # Render HTML email
    html_content = render_to_string('emails/order_confirmation.html', {
        'user': user,
        'order': order,
        'order_id': str(order.id)[:8].upper(),
        'dashboard_url': dashboard_url,
        'request': request,  # Pass request for building URLs in template
    })
    
    # Plain text version
    text_content = strip_tags(html_content)
    
    msg = EmailMultiAlternatives(
        subject=subject,
        body=text_content,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )
    msg.attach_alternative(html_content, "text/html")
    msg.send(fail_silently=True)
