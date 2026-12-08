
"""
Business logic for GWANI POINT bookings.
"""

from django.core.exceptions import ValidationError
from django.db import transaction

from accounts.models import User
from bookings.models import Booking
from providers.models import ProviderProfile, ProviderService


@transaction.atomic
def create_booking(
    *,
    customer,
    provider,
    service,
    description,
    scheduled_date,
    scheduled_time,
    service_address,
    proposed_price_kobo=None,
):
    """
    Create a booking after validating the customer, provider,
    catalogue service, provider listing, and price.
    """

    if customer.role != User.Role.CUSTOMER:
        raise ValidationError(
            "Only customer accounts can create bookings."
        )

    if customer.pk == provider.pk:
        raise ValidationError(
            "Customers cannot book their own provider account."
        )

    if provider.role != User.Role.PROVIDER:
        raise ValidationError(
            "The selected account is not a service provider."
        )

    if not service.is_active:
        raise ValidationError(
            "This catalogue service is currently unavailable."
        )

    try:
        profile = ProviderProfile.objects.select_for_update().get(
            user=provider
        )
    except ProviderProfile.DoesNotExist:
        raise ValidationError(
            "The selected provider does not have a provider profile."
        )

    if (
        profile.verification_status
        != ProviderProfile.VerificationStatus.APPROVED
    ):
        raise ValidationError(
            "The selected provider is not approved."
        )

    if not profile.is_available:
        raise ValidationError(
            "The selected provider is currently unavailable."
        )

    try:
        listing = ProviderService.objects.select_for_update().get(
            provider=profile,
            service=service,
            is_active=True,
        )
    except ProviderService.DoesNotExist:
        raise ValidationError(
            "The selected provider does not offer this service."
        )

    if listing.pricing_type == ProviderService.PricingType.FIXED:
        price = listing.fixed_price_kobo

        if price is None or price <= 0:
            raise ValidationError(
                "The provider's fixed price is invalid."
            )

        proposed_price = None
        agreed_price = price

    else:
        if proposed_price_kobo is None:
            raise ValidationError(
                "A proposed price is required for quotation-based services."
            )

        if proposed_price_kobo <= 0:
            raise ValidationError(
                "The proposed price must be greater than zero."
            )

        proposed_price = proposed_price_kobo
        agreed_price = None

    return Booking.objects.create(
        customer=customer,
        provider=provider,
        service=service,
        description=description,
        scheduled_date=scheduled_date,
        scheduled_time=scheduled_time,
        service_address=service_address,
        proposed_price_kobo=proposed_price,
        agreed_price_kobo=agreed_price,
        status=Booking.Status.PENDING,
    )


@transaction.atomic
def accept_booking(
    *,
    provider,
    booking_id,
    agreed_price_kobo=None,
):
    """
    Allow the assigned provider to accept a pending booking.

    Quotation-based bookings require the provider to explicitly
    confirm the proposed price.
    """

    if provider.role != User.Role.PROVIDER:
        raise ValidationError(
            "Only provider accounts can accept bookings."
        )

    try:
        booking = Booking.objects.select_for_update().get(
            pk=booking_id,
            provider=provider,
        )
    except Booking.DoesNotExist:
        raise ValidationError(
            "Booking not found or you are not authorized to manage it."
        )

    if booking.status != Booking.Status.PENDING:
        raise ValidationError(
            "Only pending bookings can be accepted."
        )

    if booking.proposed_price_kobo is not None:
        if agreed_price_kobo is None:
            raise ValidationError(
                "You must confirm the proposed price before accepting this booking."
            )

        if agreed_price_kobo != booking.proposed_price_kobo:
            raise ValidationError(
                "The confirmed price must match the customer's proposed price."
            )

        booking.agreed_price_kobo = agreed_price_kobo

    elif booking.agreed_price_kobo is None:
        raise ValidationError(
            "This booking has no valid agreed price."
        )

    booking.status = Booking.Status.ACCEPTED

    booking.save(
        update_fields=[
            "status",
            "agreed_price_kobo",
            "updated_at",
        ]
    )

    return booking


@transaction.atomic
def reject_booking(*, provider, booking_id, reason):
    """
    Allow the assigned provider to reject a pending booking.
    A rejection reason is required.
    """

    if provider.role != User.Role.PROVIDER:
        raise ValidationError(
            "Only provider accounts can reject bookings."
        )

    if not isinstance(reason, str) or not reason.strip():
        raise ValidationError(
            "A rejection reason is required."
        )

    try:
        booking = Booking.objects.select_for_update().get(
            pk=booking_id,
            provider=provider,
        )
    except Booking.DoesNotExist:
        raise ValidationError(
            "Booking not found or you are not authorized to manage it."
        )

    if booking.status != Booking.Status.PENDING:
        raise ValidationError(
            "Only pending bookings can be rejected."
        )

    booking.status = Booking.Status.REJECTED
    booking.rejection_reason = reason.strip()

    booking.save(
        update_fields=[
            "status",
            "rejection_reason",
            "updated_at",
        ]
    )

    return booking
