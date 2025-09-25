import os
import stripe
from decimal import Decimal
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from .models import Order, UploadedFile, Service, ShippingOption
from .serializers import OrderSerializer
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.core.mail import send_mail
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.http import HttpResponse

stripe.api_key = os.environ.get("STRIPE_SECRET_KEY", "")

class PresignedUploadView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        import boto3
        from botocore.client import Config
        s3 = boto3.client('s3',
                          aws_access_key_id=os.environ.get('AWS_ACCESS_KEY_ID'),
                          aws_secret_access_key=os.environ.get('AWS_SECRET_ACCESS_KEY'),
                          config=Config(signature_version='s3v4'),
                          region_name=os.environ.get('AWS_REGION'))
        bucket = os.environ.get('AWS_S3_BUCKET')
        file_names = request.data.get('filenames', [])
        if not file_names:
            return Response({"detail": "filenames required"}, status=400)
        out = []
        for name in file_names:
            key = f"uploads/{name}"
            presigned = s3.generate_presigned_url('put_object',
                                                  Params={'Bucket': bucket, 'Key': key, 'ACL': 'private'},
                                                  ExpiresIn=900)
            out.append({'filename': name, 's3_key': key, 'url': presigned})
        return Response(out)

class CreateOrderAndCheckoutSession(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        data = request.data.copy()
        serializer = OrderSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        order = serializer.save()
        order.status = "payment_pending"
        order.save()

        line_items = []
        for item in order.items.all():
            line_items.append({
                "price_data": {
                    "currency": order.currency,
                    "product_data": {"name": item.service.name},
                    "unit_amount": int(item.unit_price * 100),
                },
                "quantity": item.quantity
            })
        if order.shipping_option:
            line_items.append({
                "price_data": {
                    "currency": order.currency,
                    "product_data": {"name": f"Shipping - {order.shipping_option.name}"},
                    "unit_amount": int(order.shipping_option.price * 100),
                },
                "quantity": 1
            })

        success_url = request.data.get('success_url') or os.environ.get('FRONTEND_SUCCESS_URL', '')
        cancel_url = request.data.get('cancel_url') or os.environ.get('FRONTEND_CANCEL_URL', '')

        session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            mode="payment",
            line_items=line_items,
            customer_email=order.customer_email,
            metadata={"order_id": str(order.id)},
            success_url=success_url + "?session_id={CHECKOUT_SESSION_ID}",
            cancel_url=cancel_url,
        )
        order.stripe_session_id = session.id
        order.save()
        return Response({"checkout_session_id": session.id, "checkout_url": session.url})

@method_decorator(csrf_exempt, name='dispatch')
class StripeWebhookView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        payload = request.body
        sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
        endpoint_secret = os.environ.get('STRIPE_WEBHOOK_SECRET')
        try:
            event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
        except ValueError as e:
            return HttpResponse(status=400)
        except stripe.error.SignatureVerificationError as e:
            return HttpResponse(status=400)

        if event['type'] == 'checkout.session.completed':
            session = event['data']['object']
            order_id = session.get('metadata', {}).get('order_id')
            if order_id:
                try:
                    order = Order.objects.get(id=order_id)
                    order.status = "paid"
                    order.stripe_payment_intent = session.get('payment_intent') or session.get('payment_intent')
                    order.save()
                    send_confirmation_emails(order)
                except Order.DoesNotExist:
                    pass
        return HttpResponse(status=200)


def send_confirmation_emails(order: Order):
    subject = f"Order Received: {order.id}"
    client_msg = f"Hi {order.customer_name},\n\nThanks — we received your order {order.id}. We will process it shortly.\n\nTotal: {order.total_amount} {order.currency}\n\nRegards."
    admin_msg = f"New order {order.id}\nCustomer: {order.customer_name} ({order.customer_email})\nTotal: {order.total_amount}\n\nView files in S3 or admin panel."

    send_mail(subject, client_msg, os.environ.get('EMAIL_FROM', 'orders@example.com'), [order.customer_email])
    admin_email = os.environ.get('ADMIN_EMAIL')
    if admin_email:
        send_mail("New order received", admin_msg, os.environ.get('EMAIL_FROM', 'orders@example.com'), [admin_email])
