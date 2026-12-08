
"""
Payment processing fee quotation for GWANI POINT.

Flutterwave provides the fee quote.
All monetary values returned by this module are stored in kobo.
"""

from django.core.exceptions import ValidationError

from payments.models import Payment
from payments.services.flutterwave_service import (
    FlutterwaveAPIError,
    flutterwave_request,
)


FLUTTERWAVE_PAYMENT_TYPES = {
    Payment.PaymentMethod.CARD: "card",
    Payment.PaymentMethod.BANK_TRANSFER: "bank_transfer",
}


def quote_processing_fee(
    *,
    service_amount_kobo,
    payment_method,
):
    """
    Request a processing-fee quote from Flutterwave.

    Args:
        service_amount_kobo: Agreed service price in kobo.
        payment_method: A supported Payment.PaymentMethod value.

    Returns:
        A dictionary containing:
            service_amount_kobo
            processing_fee_kobo
            charged_amount_kobo
            currency

    Raises:
        ValidationError: Invalid amount or payment method.
        FlutterwaveAPIError: Invalid or unsuccessful gateway response.
    """

    if (
        isinstance(service_amount_kobo, bool)
        or not isinstance(service_amount_kobo, int)
        or service_amount_kobo <= 0
    ):
        raise ValidationError(
            "The service amount must be a positive whole number of kobo."
        )

    if service_amount_kobo % 100 != 0:
        raise ValidationError(
            "The service amount must be a whole number of naira "
            "for Flutterwave fee quotation."
        )

    if payment_method not in FLUTTERWAVE_PAYMENT_TYPES:
        raise ValidationError(
            "Select a supported payment method."
        )

    amount_naira = service_amount_kobo // 100

    response = flutterwave_request(
        method="GET",
        endpoint="transactions/fee",
        params={
            "amount": amount_naira,
            "currency": "NGN",
            "payment_type": (
                FLUTTERWAVE_PAYMENT_TYPES[payment_method]
            ),
        },
    )

    data = response.get("data")

    if not isinstance(data, dict):
        raise FlutterwaveAPIError(
            "Flutterwave returned an invalid fee quotation."
        )

    if data.get("currency") != "NGN":
        raise FlutterwaveAPIError(
            "Flutterwave returned an unexpected fee currency."
        )

    charge_amount = data.get("charge_amount")
    fee = data.get("fee")

    for field_name, value in (
        ("charge_amount", charge_amount),
        ("fee", fee),
    ):
        if (
            isinstance(value, bool)
            or not isinstance(value, int)
            or value < 0
        ):
            raise FlutterwaveAPIError(
                f"Flutterwave returned an invalid {field_name}."
            )

    if charge_amount < amount_naira:
        raise FlutterwaveAPIError(
            "Flutterwave returned a charge amount below "
            "the agreed service price."
        )

    return {
        "service_amount_kobo": service_amount_kobo,
        "processing_fee_kobo": fee * 100,
        "charged_amount_kobo": charge_amount * 100,
        "currency": "NGN",
    }
