import json
from decimal import Decimal

from course.models import Course, Product

CART_COOKIE_KEY = 'codenest_cart'
CART_MAX_AGE = 60 * 60 * 24 * 14


def _empty_cart():
    return {
        'courses': [],
        'products': {},
    }


def read_cart(request):
    raw = request.COOKIES.get(CART_COOKIE_KEY)
    if not raw:
        return _empty_cart()

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return _empty_cart()

    courses = data.get('courses', [])
    products = data.get('products', {})

    if not isinstance(courses, list) or not isinstance(products, dict):
        return _empty_cart()

    return {
        'courses': [str(item) for item in courses],
        'products': {
            str(k): int(v)
            for k, v in products.items()
            if isinstance(v, int) and v > 0
        },
    }


def write_cart(response, cart):
    response.set_cookie(
        CART_COOKIE_KEY,
        json.dumps(cart),
        max_age=CART_MAX_AGE,
        samesite='Lax',
    )


def clear_cart(response):
    response.delete_cookie(CART_COOKIE_KEY)


def build_cart_snapshot(cart):
    course_ids = cart.get('courses', [])
    product_qty = cart.get('products', {})

    courses = {
        str(item.id): item
        for item in Course.objects.filter(id__in=course_ids, is_published=True).select_related('instructor')
    }
    products = {
        str(item.id): item
        for item in Product.objects.filter(id__in=list(product_qty.keys()), is_active=True)
    }

    items = []
    total = Decimal('0.00')

    for course_id in course_ids:
        course = courses.get(str(course_id))
        if not course:
            continue

        line_total = course.price
        total += line_total
        items.append({
            'id': str(course.id),
            'type': 'course',
            'name': course.title,
            'price': float(course.price),
            'quantity': 1,
            'line_total': float(line_total),
            'editable_quantity': False,
            'meta': course.instructor.name,
        })

    for product_id, qty in product_qty.items():
        product = products.get(str(product_id))
        if not product:
            continue

        quantity = max(1, int(qty))
        line_total = product.price * quantity
        total += line_total
        items.append({
            'id': str(product.id),
            'type': 'product',
            'name': product.name,
            'price': float(product.price),
            'quantity': quantity,
            'line_total': float(line_total),
            'editable_quantity': True,
            'meta': product.get_product_type_display(),
        })

    return {
        'items': items,
        'total': float(total),
        'count': len(items),
    }
