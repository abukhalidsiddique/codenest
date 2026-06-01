from django.urls import path

from . import views

urlpatterns = [
    path('cart/items/', views.cart_items_api, name='cart_items_api'),
    path('cart/add/', views.cart_add_api, name='cart_add_api'),
    path('cart/update/', views.cart_update_api, name='cart_update_api'),
    path('cart/remove/', views.cart_remove_api, name='cart_remove_api'),
    path('cart/clear/', views.cart_clear_api, name='cart_clear_api'),
    path('checkout/', views.checkout_view, name='checkout'),
    path('checkout/course/<uuid:course_id>/', views.checkout_course_view, name='checkout_course'),
    path('order-success/', views.order_success_view, name='order_success'),
]
