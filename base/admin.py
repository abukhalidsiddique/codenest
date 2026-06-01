from django.contrib import admin
from .models import Order

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_id', 'user', 'course', 'amount', 'payment_method', 'payment_status', 'order_status', 'created_at']
    list_filter = ['payment_status', 'order_status', 'payment_method', 'created_at']
    search_fields = ['order_id', 'user__email', 'user__name', 'transaction_id', 'customer_phone']
    readonly_fields = ['id', 'created_at', 'updated_at']

    def order_id(self, obj):
        return str(obj.id)[:8]
    order_id.short_description = 'Order ID'
