from django.urls import path
from .views import PresignedUploadView, CreateOrderAndCheckoutSession, StripeWebhookView

urlpatterns = [
    path('presign/', PresignedUploadView.as_view(), name='presign'),
    path('create/', CreateOrderAndCheckoutSession.as_view(), name='create_order'),
    path('stripe/webhook/', StripeWebhookView.as_view(), name='stripe_webhook'),
]
