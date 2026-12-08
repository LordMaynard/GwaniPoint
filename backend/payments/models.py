
"""
Database models for GWANI POINT payments.
"""

import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


def generate_transaction_reference():
    """Generate a unique reference for a payment attempt."""

    return f"GP-{uuid.uuid4().hex.upper()}"


class Payment(models.Model):
    """
    Records an individual payment attempt for a booking.

    A booking can have multiple payment attempts over time,
    but only one active attempt and one successful payment.
    """

    class Gateway(models.TextChoices):
        FLUTTERWAVE = "flutterwave", "Flutterwave"

    class PaymentMethod(models.TextChoices):
        CARD = "card", "Card"
        BANK_TRANSFER = "bank_transfer", "Bank Transfer"

    class Status(models.TextChoices):
        CREATED = "created", "Created"
        PENDING = "pending", "Pending"
        SUCCESSFUL = "successful", "Successful"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"
        EXPIRED = "expired", "Expired"

    booking = models.ForeignKey(
        "bookings.Booking",
        on_delete=models.PROTECT,
        related_name="payments",
    )

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="customer_payments",
    )

    provider = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="provider_payments",
    )

    gateway = models.CharField(
        max_length=20,
        choices=Gateway.choices,
        default=Gateway.FLUTTERWAVE,
    )

    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.CARD,
    )

    currency = models.CharField(
        max_length=3,
        default="NGN",
    )

    transaction_reference = models.CharField(
        max_length=100,
        unique=True,
        default=generate_transaction_reference,
        editable=False,
    )

    gateway_transaction_id = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True,
    )

    gateway_reference = models.CharField(
        max_length=150,
        blank=True,
    )

    checkout_url = models.URLField(
        max_length=1000,
        blank=True,
    )

    # All monetary amounts are stored in kobo.
    service_amount_kobo = models.PositiveBigIntegerField(
        validators=[MinValueValidator(1)],
    )

    platform_commission_kobo = models.PositiveBigIntegerField(
        validators=[MinValueValidator(0)],
    )

    provider_net_kobo = models.PositiveBigIntegerField(
        validators=[MinValueValidator(0)],
    )

    # Estimated fee returned by Flutterwave.
    processing_fee_kobo = models.PositiveBigIntegerField(
        default=0,
        validators=[MinValueValidator(0)],
    )

    # Estimated total expected from the customer.
    quoted_charge_amount_kobo = models.PositiveBigIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
    )

    # Actual amount confirmed by transaction verification.
    charged_amount_kobo = models.PositiveBigIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.CREATED,
        db_index=True,
    )

    paid_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    expires_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ["-created_at"]

        constraints = [
            models.CheckConstraint(
                condition=Q(service_amount_kobo__gt=0),
                name="payment_service_amount_positive",
            ),
            models.CheckConstraint(
                condition=Q(
                    platform_commission_kobo__lte=models.F(
                        "service_amount_kobo"
                    )
                ),
                name="payment_commission_within_service_amount",
            ),
            models.CheckConstraint(
                condition=Q(
                    provider_net_kobo=(
                        models.F("service_amount_kobo")
                        - models.F("platform_commission_kobo")
                    )
                ),
                name="payment_provider_net_matches_amounts",
            ),
            models.UniqueConstraint(
                fields=["booking"],
                condition=Q(status="successful"),
                name="unique_successful_booking_payment",
            ),
            models.UniqueConstraint(
                fields=["booking"],
                condition=Q(
                    status__in=["created", "pending"]
                ),
                name="payment_one_active_attempt",
            ),
        ]

        indexes = [
            models.Index(
                fields=["customer", "status"],
                name="payment_customer_status_idx",
            ),
            models.Index(
                fields=["provider", "status"],
                name="payment_provider_status_idx",
            ),
            models.Index(
                fields=["booking", "created_at"],
                name="payment_booking_created_idx",
            ),
        ]

    def __str__(self):
        return (
            f"Payment {self.transaction_reference} "
            f"for Booking #{self.booking_id} ({self.status})"
        )
