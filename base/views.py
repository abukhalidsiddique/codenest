import uuid

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST
from django.contrib import messages

from course.models import Course, Product
from enrollment.models import Enrollment
from .models import Order
from .cart import build_cart_snapshot, clear_cart, read_cart, write_cart


@require_GET
def cart_items_api(request):
    cart = read_cart(request)
    return JsonResponse(build_cart_snapshot(cart))


@require_POST
def cart_add_api(request):
    item_type = request.POST.get('type')
    item_id = request.POST.get('id')
    quantity = int(request.POST.get('quantity', '1') or '1')

    cart = read_cart(request)

    if item_type == 'course':
        exists = Course.objects.filter(id=item_id, is_published=True).exists()
        if not exists:
            return JsonResponse({'ok': False, 'message': 'Course not found'}, status=404)

        if item_id not in cart['courses']:
            cart['courses'].append(item_id)

    elif item_type == 'product':
        exists = Product.objects.filter(id=item_id, is_active=True).exists()
        if not exists:
            return JsonResponse({'ok': False, 'message': 'Product not found'}, status=404)

        prev_qty = cart['products'].get(item_id, 0)
        cart['products'][item_id] = max(1, prev_qty + quantity)

    else:
        return JsonResponse({'ok': False, 'message': 'Invalid item type'}, status=400)

    payload = build_cart_snapshot(cart)
    response = JsonResponse({'ok': True, **payload})
    write_cart(response, cart)
    return response


@require_POST
def cart_update_api(request):
    item_type = request.POST.get('type')
    item_id = request.POST.get('id')
    quantity = int(request.POST.get('quantity', '1') or '1')

    cart = read_cart(request)

    if item_type != 'product':
        return JsonResponse({'ok': False, 'message': 'Only product quantity is editable'}, status=400)

    if item_id not in cart['products']:
        return JsonResponse({'ok': False, 'message': 'Item not in cart'}, status=404)

    if quantity <= 0:
        cart['products'].pop(item_id, None)
    else:
        cart['products'][item_id] = quantity

    payload = build_cart_snapshot(cart)
    response = JsonResponse({'ok': True, **payload})
    write_cart(response, cart)
    return response


@require_POST
def cart_remove_api(request):
    item_type = request.POST.get('type')
    item_id = request.POST.get('id')

    cart = read_cart(request)

    if item_type == 'course':
        cart['courses'] = [cid for cid in cart['courses'] if cid != item_id]
    elif item_type == 'product':
        cart['products'].pop(item_id, None)
    else:
        return JsonResponse({'ok': False, 'message': 'Invalid item type'}, status=400)

    payload = build_cart_snapshot(cart)
    response = JsonResponse({'ok': True, **payload})
    write_cart(response, cart)
    return response


@require_POST
def cart_clear_api(request):
    response = JsonResponse({'ok': True, 'items': [], 'count': 0, 'total': 0})
    clear_cart(response)
    return response


@login_required(login_url='login')
def checkout_view(request):
    if request.user.role == 'instructor' or request.user.role == 'admin':
        messages.error(request, 'Only students and viewers can make purchases.')
        return redirect('home')
    cart = read_cart(request)
    snapshot = build_cart_snapshot(cart)

    if request.method == 'POST':
        # Get selected payment method and customer info
        payment_method = request.POST.get('payment_method', 'bkash')
        customer_name = request.POST.get('customer_name', '')
        customer_phone = request.POST.get('customer_phone', '')
        customer_email = request.POST.get('customer_email', '')
        notes = request.POST.get('notes', '')

        # Process each course in cart
        created_orders = []
        for item in snapshot['items']:
            if item['type'] != 'course':
                continue
            
            course_id = item['id']
            amount = item['price']
            
            # Create order
            order = Order.objects.create(
                user=request.user,
                course_id=course_id,
                amount=amount,
                payment_method=payment_method,
                payment_status='completed',  # Fake payment - always completed
                order_status='confirmed',
                customer_name=customer_name or request.user.name,
                customer_phone=customer_phone or request.user.phone,
                customer_email=customer_email or request.user.email,
                notes=notes,
                transaction_id=f"TXN-{uuid.uuid4().hex[:12].upper()}"
            )
            created_orders.append(order)
            
            # Create enrollment (if not exists)
            enrollment, created = Enrollment.objects.get_or_create(
                user=request.user,
                course_id=course_id,
                defaults={'progress': 0}
            )
        
        # Send confirmation email
        if created_orders:
            try:
                from accounts.utils import send_order_confirmation_email
                # Send email for the first order (or aggregate)
                send_order_confirmation_email(request, request.user, created_orders[0])
            except Exception as e:
                # Log error but don't break flow
                pass
        
        response = redirect('order_success')
        clear_cart(response)
        return response

    context = {
        'cart': snapshot,
    }
    return render(request, 'base/checkout.html', context)


@login_required(login_url='login')
def checkout_course_view(request, course_id):
    course = get_object_or_404(Course, id=course_id, is_published=True)
    if Enrollment.objects.filter(user=request.user, course=course).exists():
        return redirect('course_detail', course_id=course.id)

    cart = read_cart(request)
    if str(course.id) not in cart['courses']:
        cart['courses'].append(str(course.id))

    response = redirect('checkout')
    write_cart(response, cart)
    return response


@login_required(login_url='login')
def order_success_view(request):
    # Get the most recent order for this user
    latest_order = Order.objects.filter(user=request.user).order_by('-created_at').first()
    
    context = {
        'order_id': str(latest_order.id)[:8].upper() if latest_order else 'N/A',
        'payment_method': latest_order.get_payment_method_display() if latest_order else 'N/A',
        'total': latest_order.amount if latest_order else 0,
        'transaction_id': latest_order.transaction_id if latest_order else None,
        'date': latest_order.created_at.strftime('%d %B %Y, %H:%M') if latest_order else 'N/A',
    }
    return render(request, 'base/order-success.html', context)
