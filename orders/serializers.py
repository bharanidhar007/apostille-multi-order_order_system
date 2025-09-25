from rest_framework import serializers
from .models import Order, OrderItem, UploadedFile, Service, ShippingOption

class OrderItemSerializer(serializers.ModelSerializer):
    service_code = serializers.CharField(write_only=True)

    class Meta:
        model = OrderItem
        fields = ['id', 'service', 'service_code', 'quantity', 'unit_price', 'line_total']
        read_only_fields = ['id', 'service', 'unit_price', 'line_total']

    def validate(self, data):
        service_code = data.pop('service_code', None)
        if not service_code:
            raise serializers.ValidationError("service_code is required.")
        try:
            service = Service.objects.get(code=service_code)
        except Service.DoesNotExist:
            raise serializers.ValidationError("Invalid service_code.")
        data['service'] = service
        return data

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True)
    files = serializers.ListField(child=serializers.CharField(), write_only=True, required=False)
    class Meta:
        model = Order
        fields = ['id', 'customer_name', 'customer_email', 'customer_phone',
                  'shipping_option', 'shipping_address', 'notes',
                  'currency', 'total_amount', 'status', 'items', 'files']
        read_only_fields = ['id', 'total_amount', 'status']

    def create(self, validated_data):
        items_data = validated_data.pop('items')
        files = validated_data.pop('files', [])
        shipping_option = validated_data.get('shipping_option', None)
        order = Order.objects.create(**validated_data)
        total = 0
        for item in items_data:
            service = item['service']
            quantity = item.get('quantity', 1)
            unit_price = service.base_price
            line_total = unit_price * quantity
            OrderItem.objects.create(order=order, service=service,
                                     quantity=quantity, unit_price=unit_price,
                                     line_total=line_total)
            total += line_total
        if shipping_option:
            total += float(shipping_option.price)
        order.total_amount = total
        order.save()
        for s3_key in files:
            UploadedFile.objects.create(order=order, filename=s3_key.split('/')[-1], s3_key=s3_key)
        return order
