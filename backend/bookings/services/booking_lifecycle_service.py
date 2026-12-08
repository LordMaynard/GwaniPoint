
"""
Business logic for managing the GWANI POINT booking lifecycle.
"""

from django.core.exceptions import ValidationError
from django.db import transaction

from accounts.models import User
from bookings.models import Booking


@transaction.atomic
def start_booking(*, provider, booking_id):
    """
    Allow the assigned provider to start an accepted booking.
    """

    if provider.role != User.Role.PROVIDER:
        raise ValidationError(
            "Only provider accounts can start bookings."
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

    if booking.status != Booking.Status.ACCEPTED:
        raise ValidationError(
            "Only accepted bookings can be started."
        )

    booking.status = Booking.Status.IN_PROGRESS

    booking.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    return booking


@transaction.atomic
def complete_booking(*, provider, booking_id):
    """
    Allow the assigned provider to mark an in-progress booking as completed.
    """

    if provider.role != User.Role.PROVIDER:
        raise ValidationError(
            "Only provider accounts can complete bookings."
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

    if booking.status != Booking.Status.IN_PROGRESS:
        raise ValidationError(
            "Only in-progress bookings can be completed."
        )

    booking.status = Booking.Status.COMPLETED

    booking.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    return booking
