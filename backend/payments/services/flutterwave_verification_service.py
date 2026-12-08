
"""
Flutterwave transaction verification for GWANI POINT.

A payment is marked successful only after its transaction
has been independently verified with Flutterwave.

Transactions can be verified using either:
- The Flutterwave transaction ID.
- GWANI POINT's unique transaction reference.
"""

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from payments.models import Payment
from payments.services.flutterwave_service import (
    FlutterwaveAPIError,
    flutterwave_request,
)


def _normalize_transaction_id(*, value, field_name):
    """Validate and normalize a transaction ID returned by Flutterwave."""

    if isinstance(value, bool):
        raise FlutterwaveAPIError(
            f"Flutterwave returned an invalid {field_name}."
        )

    if isinstance(value, int):
        if value <= 0:
            raise FlutterwaveAPIError(
                f"Flutterwave returned an invalid {field_name}."
            )

        return str(value)

    if isinstance(value, str) and value.isdigit():
        normalized_value = str(int(value))

        if normalized_value != "0":
            return normalized_value

    raise FlutterwaveAPIError(
        f"Flutterwave returned an invalid {field_name}."
    )


def _validate_requested_transaction_id(*, transaction_id):
    """Validate a transaction ID supplied by a caller."""

    if (
        isinstance(transaction_id, bool)
        or not isinstance(transaction_id, (int, str))
        or not str(transaction_id).isdigit()
        or int(transaction_id) <= 0
    ):
        raise ValidationError(
            "A valid Flutterwave transaction ID is required."
        )

    return str(int(transaction_id))


def _validate_transaction_amount(*, value, field_name):
    """Validate a transaction amount returned by Flutterwave."""

    if (
        isinstance(value, bool)
        or not isinstance(value, int)
        or value <= 0
    ):
        raise FlutterwaveAPIError(
            f"Flutterwave returned an invalid {field_name}."
        )

    return value


def _fetch_transaction_details(
    *,
    payment,
    transaction_id=None,
):
    """
    Retrieve transaction details from Flutterwave.

    Use the transaction ID when supplied. Otherwise, look up the
    transaction using GWANI POINT's unique transaction reference.
    """

    if transaction_id is not None:
        response = flutterwave_request(
            method="GET",
            endpoint=f"transactions/{transaction_id}/verify",
        )
    else:
        response = flutterwave_request(
            method="GET",
            endpoint="transactions/verify_by_reference",
            params={
                "tx_ref": payment.transaction_reference,
            },
        )

    if not isinstance(response, dict):
        raise FlutterwaveAPIError(
            "Flutterwave returned an invalid verification response."
        )

    data = response.get("data")

    if not isinstance(data, dict):
        raise FlutterwaveAPIError(
            "Flutterwave returned invalid transaction details."
        )

    verified_transaction_id = _normalize_transaction_id(
        value=data.get("id"),
        field_name="transaction ID",
    )

    if (
        transaction_id is not None
        and verified_transaction_id != transaction_id
    ):
        raise FlutterwaveAPIError(
            "The verified transaction ID does not match."
        )

    return data, verified_transaction_id


def verify_flutterwave_payment(
    *,
    payment,
    transaction_id=None,
):
    """
    Verify a payment transaction with Flutterwave.

    If transaction_id is omitted, the transaction is looked up
    using the payment's unique GWANI POINT transaction reference.

    Expired local payment attempts remain eligible for verification.
    A delayed successful gateway transaction must not be discarded
    merely because the local checkout session has expired.

    Amounts received from Flutterwave are in naira.
    GWANI POINT stores monetary values in kobo.
    """

    if not isinstance(payment, Payment):
        raise ValidationError(
            "A valid payment record is required."
        )

    if transaction_id is not None:
        transaction_id = _validate_requested_transaction_id(
            transaction_id=transaction_id,
        )

    payment.refresh_from_db()

    # Make repeated verification requests safe.
    if payment.status == Payment.Status.SUCCESSFUL:
        if transaction_id is None:
            return payment

        if payment.gateway_transaction_id == transaction_id:
            return payment

        raise ValidationError(
            "This payment has already been verified with "
            "a different transaction."
        )

    # EXPIRED is included because a gateway may confirm a payment
    # after the local checkout session has expired.
    if payment.status not in (
        Payment.Status.CREATED,
        Payment.Status.PENDING,
        Payment.Status.EXPIRED,
    ):
        raise ValidationError(
            "This payment is not available for verification."
        )

    if payment.gateway != Payment.Gateway.FLUTTERWAVE:
        raise ValidationError(
            "This payment does not use the Flutterwave gateway."
        )

    quoted_amount = payment.quoted_charge_amount_kobo

    if (
        isinstance(quoted_amount, bool)
        or not isinstance(quoted_amount, int)
        or quoted_amount <= 0
        or quoted_amount % 100 != 0
    ):
        raise ValidationError(
            "This payment has no valid confirmed checkout amount."
        )

    expected_amount_naira = quoted_amount // 100

    data, normalized_transaction_id = _fetch_transaction_details(
        payment=payment,
        transaction_id=transaction_id,
    )

    if data.get("tx_ref") != payment.transaction_reference:
        raise ValidationError(
            "The Flutterwave transaction reference does not "
            "match this payment."
        )

    if data.get("currency") != payment.currency:
        raise ValidationError(
            "The Flutterwave transaction currency does not match."
        )

    if data.get("status") != "successful":
        raise ValidationError(
            "Flutterwave has not confirmed a successful payment."
        )

    transaction_amount = _validate_transaction_amount(
        value=data.get("amount"),
        field_name="transaction amount",
    )

    charged_amount = _validate_transaction_amount(
        value=data.get("charged_amount"),
        field_name="charged amount",
    )

    if transaction_amount < expected_amount_naira:
        raise ValidationError(
            "The transaction amount is below the expected payment."
        )

    if charged_amount < expected_amount_naira:
        raise ValidationError(
            "The actual charged amount is below the expected payment."
        )

    gateway_reference = data.get("flw_ref", "")

    if not isinstance(gateway_reference, str):
        raise FlutterwaveAPIError(
            "Flutterwave returned an invalid gateway reference."
        )

    try:
        with transaction.atomic():
            locked_payment = Payment.objects.select_for_update().get(
                pk=payment.pk
            )

            if locked_payment.status == Payment.Status.SUCCESSFUL:
                if (
                    locked_payment.gateway_transaction_id
                    == normalized_transaction_id
                ):
                    return locked_payment

                raise ValidationError(
                    "This payment has already been verified with "
                    "a different transaction."
                )

            if locked_payment.status not in (
                Payment.Status.CREATED,
                Payment.Status.PENDING,
                Payment.Status.EXPIRED,
            ):
                raise ValidationError(
                    "This payment is no longer available for verification."
                )

            locked_payment.gateway_transaction_id = (
                normalized_transaction_id
            )
            locked_payment.gateway_reference = gateway_reference
            locked_payment.charged_amount_kobo = charged_amount * 100
            locked_payment.status = Payment.Status.SUCCESSFUL
            locked_payment.paid_at = timezone.now()

            locked_payment.save(
                update_fields=[
                    "gateway_transaction_id",
                    "gateway_reference",
                    "charged_amount_kobo",
                    "status",
                    "paid_at",
                    "updated_at",
                ]
            )

    except IntegrityError as exc:
        raise ValidationError(
            "This transaction has already been assigned to another "
            "payment, or this booking already has a successful payment."
        ) from exc

    return locked_payment
