
"""
URL configuration for GWANI POINT payments.
"""

from django.urls import path

from payments.views import (
    CustomerPaymentInitiationView,
    CustomerFlutterwaveCheckoutView,
    FlutterwavePaymentCallbackView,
    FlutterwaveWebhookView,
)


app_name = "payments"


urlpatterns = [
    # Customer initiates payment for an accepted booking.
    path(
        "bookings/<int:booking_id>/initiate/",
        CustomerPaymentInitiationView.as_view(),
        name="payment-initiate",
    ),

    # Customer starts Flutterwave hosted checkout.
    path(
        "<int:payment_id>/checkout/",
        CustomerFlutterwaveCheckoutView.as_view(),
        name="payment-checkout",
    ),

    # Flutterwave redirects the customer after checkout.
    path(
        "flutterwave/callback/",
        FlutterwavePaymentCallbackView.as_view(),
        name="flutterwave-callback",
    ),

    # Flutterwave sends server-to-server payment notifications.
    path(
        "flutterwave/webhook/",
        FlutterwaveWebhookView.as_view(),
        name="flutterwave-webhook",
    ),
]
