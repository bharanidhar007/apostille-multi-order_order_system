from django.contrib import admin
from .models import Order, UploadedFile, Service, ShippingOption, OrderItem

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id','customer_email','status','total_amount','created_at')
    readonly_fields = ('stripe_session_id','stripe_payment_intent')

@admin.register(UploadedFile)
class UploadedFileAdmin(admin.ModelAdmin):
    list_display = ('order','filename','uploaded_at')

admin.site.register(Service)
admin.site.register(ShippingOption)
admin.site.register(OrderItem)
