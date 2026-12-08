
"""
Payment initiation services for GWANI POINT.

This module validates bookings, obtains processing-fee quotations,
and creates or reuses safe payment attempts.

Payment attempts are never replaced merely because a local
checkout expiry time has passed. An expired or uncertain payment
must first be reconciled with Flutterwave.
"""

from django.core.exceptions import ValidationError
from django.db import transaction

from accounts.models import User
from bookings.models import Booking
from payments.models import Payment
from payments.services.payment_calculation_service import (
    calculate_payment_amounts,
)
from payments.services.payment_fee_service import (
    quote_processing_fee,
)


def _validate_booking_for_payment(*, booking):
    """Validate that a booking is ready for payment."""

    if booking.status != Booking.Status.ACCEPTED:
        raise ValidationError(
            "Payment is only available for accepted bookings."
        )

    if booking.agreed_price_kobo is None:
        raise ValidationError(
            "This booking does not have a confirmed service price."
        )


def _get_existing_payment_action(*, booking):
    """
    Determine whether an existing payment can be reused.

    Returns an existing CREATED payment when it can be reused.
    Raises ValidationError when another payment must be resolved
    before a new attempt can be created.
    """

    existing_payments = Payment.objects.select_for_update().filter(
        booking=booking,
    ).order_by("-created_at")

    for existing_payment in existing_payments:

        if existing_payment.status == Payment.Status.SUCCESSFUL:
            raise ValidationError(
                "This booking has already been paid for."
            )

        if existing_payment.status == Payment.Status.CREATED:
            # A CREATED payment can be reused. This is important
            # when checkout creation previously failed.
            return existing_payment

        if existing_payment.status == Payment.Status.PENDING:
            # Even if the local checkout session has expired,
            # Flutterwave may have received a successful payment.
            # Reconciliation must happen before another attempt.
            raise ValidationError(
                "An existing payment is still awaiting confirmation. "
                "Please wait while the payment is verified."
            )

        if existing_payment.status == Payment.Status.EXPIRED:
            raise ValidationError(
                "A previous payment attempt has expired and must be "
                "reconciled before another payment can be started."
            )

    # FAILED and CANCELLED attempts do not prevent a new attempt.
    return None


def create_payment_attempt(
    *,
    customer,
    booking_id,
    payment_method,
):
    """
    Create or reuse a payment attempt for an accepted booking.

    The processing fee is quoted outside database transactions
    because obtaining a quotation requires an external gateway
    request.

    The booking is locked and checked again before a new payment
    record is created.

    Existing CREATED attempts are reused. PENDING and EXPIRED
    attempts block new attempts until their gateway status has
    been safely resolved.
    """

    if customer.role != User.Role.CUSTOMER:
        raise ValidationError(
            "Only customer accounts can initiate payments."
        )

    if payment_method not in Payment.PaymentMethod.values:
        raise ValidationError(
            "Select a supported payment method."
        )

    try:
        initial_booking = Booking.objects.get(
            pk=booking_id,
            customer=customer,
        )
    except Booking.DoesNotExist:
        raise ValidationError(
            "Booking not found or you are not authorized to pay for it."
        )

    _validate_booking_for_payment(booking=initial_booking)

    initial_service_amount = initial_booking.agreed_price_kobo

    # First check whether an existing payment can be reused.
    # The booking lock serializes payment initiation for this booking.
    with transaction.atomic():
        try:
            booking = Booking.objects.select_for_update().get(
                pk=booking_id,
                customer=customer,
            )
        except Booking.DoesNotExist:
            raise ValidationError(
                "Booking not found or you are not authorized to pay for it."
            )

        _validate_booking_for_payment(booking=booking)

        if booking.agreed_price_kobo != initial_service_amount:
            raise ValidationError(
                "The agreed service price changed. "
                "Please request a new payment quote."
            )

        existing_payment = _get_existing_payment_action(
            booking=booking,
        )

        if existing_payment is not None:
            if existing_payment.payment_method != payment_method:
                raise ValidationError(
                    "An existing payment attempt uses a different "
                    "payment method. Please continue with that attempt."
                )

            return existing_payment

    # No reusable or unresolved payment exists.
    # Calculate the service amounts and obtain the processing fee.
    amounts = calculate_payment_amounts(
        service_amount_kobo=initial_service_amount,
    )

    fee_quote = quote_processing_fee(
        service_amount_kobo=initial_service_amount,
        payment_method=payment_method,
    )

    # Lock and recheck everything because another request could
    # have created a payment while the fee quotation was obtained.
    with transaction.atomic():
        try:
            booking = Booking.objects.select_for_update().get(
                pk=booking_id,
                customer=customer,
            )
        except Booking.DoesNotExist:
            raise ValidationError(
                "Booking not found or you are not authorized to pay for it."
            )

        _validate_booking_for_payment(booking=booking)

        if booking.agreed_price_kobo != initial_service_amount:
            raise ValidationError(
                "The agreed service price changed. "
                "Please request a new payment quote."
            )

        existing_payment = _get_existing_payment_action(
            booking=booking,
        )

        if existing_payment is not None:
            if existing_payment.payment_method != payment_method:
                raise ValidationError(
                    "An existing payment attempt uses a different "
                    "payment method. Please continue with that attempt."
                )

            return existing_payment

        payment = Payment.objects.create(
            booking=booking,
            customer=booking.customer,
            provider=booking.provider,
            payment_method=payment_method,
            service_amount_kobo=amounts["service_amount_kobo"],
            platform_commission_kobo=(
                amounts["platform_commission_kobo"]
            ),
            provider_net_kobo=amounts["provider_net_kobo"],
            processing_fee_kobo=(
                fee_quote["processing_fee_kobo"]
            ),
            quoted_charge_amount_kobo=(
                fee_quote["charged_amount_kobo"]
            ),
            currency="NGN",
            status=Payment.Status.CREATED,
        )

    return payment
