
"""
Flutterwave hosted checkout service for GWANI POINT.

Creates hosted checkout sessions and stores their URLs against
the corresponding payment records.

A pending payment is never given a new checkout session simply
because its local checkout session has expired. The existing
transaction must first be reconciled with Flutterwave.
"""

from datetime import timedelta
from urllib.parse import urlsplit

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from payments.models import Payment
from payments.services.flutterwave_service import (
    FlutterwaveAPIError,
    FlutterwaveConfigurationError,
    flutterwave_request,
)


PAYMENT_OPTIONS = {
    Payment.PaymentMethod.CARD: "card",
    Payment.PaymentMethod.BANK_TRANSFER: "banktransfer",
}

CHECKOUT_SESSION_MINUTES = 30

FLUTTERWAVE_CALLBACK_PATH = (
    "/api/payments/flutterwave/callback/"
)


def _get_redirect_url():
    """Build and validate the publicly reachable callback URL."""

    backend_url = settings.BACKEND_PUBLIC_URL.strip().rstrip("/")

    if not backend_url:
        raise FlutterwaveConfigurationError(
            "BACKEND_PUBLIC_URL is not configured."
        )

    parsed_url = urlsplit(backend_url)

    if (
        parsed_url.scheme != "https"
        or not parsed_url.hostname
        or parsed_url.username
        or parsed_url.password
        or parsed_url.query
        or parsed_url.fragment
    ):
        raise FlutterwaveConfigurationError(
            "BACKEND_PUBLIC_URL must be a valid public HTTPS URL."
        )

    if parsed_url.hostname.lower() == (
        "your-public-backend-domain.com"
    ):
        raise FlutterwaveConfigurationError(
            "Replace the placeholder BACKEND_PUBLIC_URL "
            "with your actual public backend URL."
        )

    return f"{backend_url}{FLUTTERWAVE_CALLBACK_PATH}"


def _validate_payment_for_checkout(*, payment):
    """Validate that a payment is ready for hosted checkout."""

    if payment.status != Payment.Status.CREATED:
        raise ValidationError(
            "Only newly created payments can start checkout."
        )

    if payment.currency != "NGN":
        raise ValidationError(
            "GWANI POINT currently supports NGN payments only."
        )

    if payment.payment_method not in PAYMENT_OPTIONS:
        raise ValidationError(
            "This payment method is not supported."
        )

    if payment.booking.status != payment.booking.Status.ACCEPTED:
        raise ValidationError(
            "The booking must be accepted before checkout."
        )

    if (
        payment.booking.agreed_price_kobo
        != payment.service_amount_kobo
    ):
        raise ValidationError(
            "The agreed booking price has changed. "
            "A new payment quote is required."
        )

    amount_kobo = payment.quoted_charge_amount_kobo

    if (
        isinstance(amount_kobo, bool)
        or not isinstance(amount_kobo, int)
        or amount_kobo <= 0
        or amount_kobo % 100 != 0
    ):
        raise ValidationError(
            "The quoted payment amount is invalid."
        )


def _validate_existing_pending_checkout(*, payment, current_time):
    """
    Prevent a pending or uncertain payment from starting
    another checkout session.

    Return the existing payment only when its checkout URL
    is present and its recorded expiry is still in the future.
    """

    if payment.status != Payment.Status.PENDING:
        return None

    if not payment.checkout_url:
        raise ValidationError(
            "This payment is awaiting confirmation. "
            "It must be verified before another checkout can be created."
        )

    if payment.expires_at is None:
        raise ValidationError(
            "The checkout expiry is unknown. "
            "This payment must be verified before another checkout "
            "can be created."
        )

    if payment.expires_at <= current_time:
        raise ValidationError(
            "This checkout session has expired. "
            "The payment must be verified before another checkout "
            "can be created."
        )

    return payment


def _build_checkout_payload(*, payment, redirect_url):
    """Build the request body expected by Flutterwave."""

    customer = payment.customer

    customer_details = {
        "email": customer.email,
    }

    customer_name = customer.get_full_name().strip()

    if customer_name:
        customer_details["name"] = customer_name

    if customer.phone_number:
        customer_details["phone_number"] = customer.phone_number

    return {
        "tx_ref": payment.transaction_reference,
        "amount": payment.quoted_charge_amount_kobo // 100,
        "currency": "NGN",
        "redirect_url": redirect_url,
        "payment_options": PAYMENT_OPTIONS[
            payment.payment_method
        ],
        "customer": customer_details,
        "customizations": {
            "title": "GWANI POINT",
            "description": "Payment for your booked service.",
        },
        "configuration": {
            "session_duration": CHECKOUT_SESSION_MINUTES,
            "max_retry_attempt": 3,
        },
    }


def _validate_checkout_url(*, checkout_url):
    """Accept only secure Flutterwave hosted checkout URLs."""

    if not isinstance(checkout_url, str) or not checkout_url.strip():
        raise FlutterwaveAPIError(
            "Flutterwave did not return a checkout URL."
        )

    checkout_url = checkout_url.strip()
    parsed_url = urlsplit(checkout_url)

    try:
        port = parsed_url.port
    except ValueError:
        raise FlutterwaveAPIError(
            "Flutterwave returned an invalid checkout URL."
        )

    if (
        parsed_url.scheme != "https"
        or not parsed_url.hostname
        or parsed_url.hostname.lower() != "checkout.flutterwave.com"
        or parsed_url.username
        or parsed_url.password
        or port not in (None, 443)
    ):
        raise FlutterwaveAPIError(
            "Flutterwave returned an invalid checkout URL."
        )

    return checkout_url


def create_flutterwave_checkout(*, payment):
    """
    Create a Flutterwave hosted checkout session.

    The checkout amount includes the quoted processing fee.

    A valid existing pending checkout is reused. Expired or
    uncertain pending payments are blocked until verification.

    The external gateway request is made outside the database
    transaction. Payment and booking state are checked again
    before the checkout details are saved.
    """

    if not isinstance(payment, Payment):
        raise ValidationError(
            "A valid payment record is required."
        )

    try:
        payment = Payment.objects.select_related(
            "booking",
            "customer",
        ).get(pk=payment.pk)
    except Payment.DoesNotExist:
        raise ValidationError(
            "The payment record could not be found."
        )

    current_time = timezone.now()

    existing_checkout = _validate_existing_pending_checkout(
        payment=payment,
        current_time=current_time,
    )

    if existing_checkout is not None:
        return existing_checkout

    _validate_payment_for_checkout(payment=payment)

    redirect_url = _get_redirect_url()

    payload = _build_checkout_payload(
        payment=payment,
        redirect_url=redirect_url,
    )

    # Do not hold a database transaction open during the
    # external network request.
    response = flutterwave_request(
        method="POST",
        endpoint="payments",
        payload=payload,
    )

    if not isinstance(response, dict):
        raise FlutterwaveAPIError(
            "Flutterwave returned an invalid checkout response."
        )

    data = response.get("data")

    if not isinstance(data, dict):
        raise FlutterwaveAPIError(
            "Flutterwave returned an invalid checkout response."
        )

    checkout_url = _validate_checkout_url(
        checkout_url=data.get("link"),
    )

    with transaction.atomic():
        try:
            locked_payment = (
                Payment.objects.select_for_update()
                .select_related("booking", "customer")
                .get(pk=payment.pk)
            )
        except Payment.DoesNotExist:
            raise ValidationError(
                "The payment record could not be found."
            )

        # Another request may have completed checkout creation
        # while this request was communicating with Flutterwave.
        existing_checkout = _validate_existing_pending_checkout(
            payment=locked_payment,
            current_time=timezone.now(),
        )

        if existing_checkout is not None:
            return existing_checkout

        if locked_payment.status != Payment.Status.CREATED:
            raise ValidationError(
                "This payment is no longer available for checkout."
            )

        # The booking may have changed while the gateway request
        # was in progress, so validate it again before saving.
        _validate_payment_for_checkout(
            payment=locked_payment,
        )

        locked_payment.checkout_url = checkout_url
        locked_payment.status = Payment.Status.PENDING
        locked_payment.expires_at = (
            timezone.now()
            + timedelta(minutes=CHECKOUT_SESSION_MINUTES)
        )

        locked_payment.save(
            update_fields=[
                "checkout_url",
                "status",
                "expires_at",
                "updated_at",
            ]
        )

    return locked_payment
