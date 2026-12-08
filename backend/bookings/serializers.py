
"""
Serializers for GWANI POINT bookings and cancellations.
"""

from rest_framework import serializers

from accounts.models import User
from bookings.models import Booking, BookingCancellation
from providers.models import ProviderProfile, ProviderService


class BookingSerializer(serializers.ModelSerializer):
    customer_email = serializers.EmailField(
        source="customer.email",
        read_only=True,
    )

    provider_email = serializers.EmailField(
        source="provider.email",
        read_only=True,
    )

    service_name = serializers.CharField(
        source="service.name",
        read_only=True,
    )

    proposed_price_kobo = serializers.IntegerField(
        required=False,
        allow_null=True,
        min_value=1,
    )

    agreed_price_kobo = serializers.IntegerField(
        read_only=True,
    )

    class Meta:
        model = Booking
        fields = (
            "id",
            "customer",
            "customer_email",
            "provider",
            "provider_email",
            "service",
            "service_name",
            "description",
            "scheduled_date",
            "scheduled_time",
            "service_address",
            "proposed_price_kobo",
            "agreed_price_kobo",
            "status",
            "rejection_reason",
            "cancellation_reason",
            "created_at",
            "updated_at",
        )

        read_only_fields = (
            "id",
            "customer",
            "status",
            "agreed_price_kobo",
            "rejection_reason",
            "cancellation_reason",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        provider = attrs.get("provider")
        service = attrs.get("service")

        if provider and service:
            if provider.role != User.Role.PROVIDER:
                raise serializers.ValidationError({
                    "provider": (
                        "The selected account is not a service provider."
                    )
                })

            try:
                profile = provider.provider_profile
            except ProviderProfile.DoesNotExist:
                raise serializers.ValidationError({
                    "provider": (
                        "The selected provider has no provider profile."
                    )
                })

            if (
                profile.verification_status
                != ProviderProfile.VerificationStatus.APPROVED
            ):
                raise serializers.ValidationError({
                    "provider": (
                        "The selected provider is not approved."
                    )
                })

            if not profile.is_available:
                raise serializers.ValidationError({
                    "provider": (
                        "The selected provider is unavailable."
                    )
                })

            active_listing_exists = ProviderService.objects.filter(
                provider=profile,
                service=service,
                is_active=True,
            ).exists()

            if not active_listing_exists:
                raise serializers.ValidationError({
                    "service": (
                        "The selected provider does not currently "
                        "offer this service."
                    )
                })

        return attrs

    def validate_scheduled_date(self, value):
        from django.utils import timezone

        if value < timezone.localdate():
            raise serializers.ValidationError(
                "The scheduled date cannot be in the past."
            )

        return value


class BookingAcceptanceSerializer(serializers.Serializer):
    """
    Validate the price submitted by a provider when accepting a booking.
    """

    agreed_price_kobo = serializers.IntegerField(
        required=False,
        allow_null=True,
        min_value=1,
    )


class BookingCancellationRequestSerializer(serializers.Serializer):
    """
    Validate a cancellation request submitted by a customer or provider.
    """

    reason = serializers.CharField(
        required=True,
        allow_blank=False,
        trim_whitespace=True,
        max_length=5000,
    )

    def validate_reason(self, value):
        if not value.strip():
            raise serializers.ValidationError(
                "A cancellation reason is required."
            )

        return value.strip()


class BookingCancellationSerializer(serializers.ModelSerializer):
    """
    Return cancellation details and its administrative audit information.
    """

    requested_by_email = serializers.EmailField(
        source="requested_by.email",
        read_only=True,
    )

    reviewed_by_email = serializers.EmailField(
        source="reviewed_by.email",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = BookingCancellation
        fields = (
            "id",
            "booking",
            "requested_by",
            "requested_by_email",
            "reason",
            "status",
            "previous_booking_status",
            "requested_at",
            "reviewed_by",
            "reviewed_by_email",
            "review_note",
            "reviewed_at",
        )

        read_only_fields = fields


class BookingCancellationReviewSerializer(serializers.Serializer):
    """
    Validate an administrator's cancellation review decision.
    """

    decision = serializers.ChoiceField(
        choices=(
            ("approve", "Approve"),
            ("reject", "Reject"),
        ),
        required=True,
    )

    review_note = serializers.CharField(
        required=False,
        allow_blank=True,
        trim_whitespace=True,
        max_length=5000,
    )
