
"""
Booking cancellation services for GWANI POINT.

Handles customer/provider cancellation requests and administrative
review of cancellations for bookings where work has started.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from bookings.models import Booking, BookingCancellation


def request_booking_cancellation(*, requester, booking_id, reason):
    """
    Submit a booking cancellation request.

    Pending and accepted bookings are automatically cancelled.
    In-progress bookings require administrative review.

    Both the assigned customer and provider may request cancellation.
    """

    if not reason or not reason.strip():
        raise ValidationError({
            "reason": "A cancellation reason is required."
        })

    reason = reason.strip()

    if len(reason) > 5000:
        raise ValidationError({
            "reason": "The cancellation reason is too long."
        })

    with transaction.atomic():

        # Lock the booking to prevent simultaneous cancellation requests
        # from creating conflicting records.
        try:
            booking = (
                Booking.objects
                .select_for_update()
                .get(pk=booking_id)
            )
        except Booking.DoesNotExist:
            raise ValidationError({
                "booking": "The requested booking does not exist."
            })

        # Verify that the requester is the customer or assigned provider.
        is_customer = (
            requester.role == User.Role.CUSTOMER
            and booking.customer_id == requester.pk
        )

        is_provider = (
            requester.role == User.Role.PROVIDER
            and booking.provider_id == requester.pk
        )

        if not (is_customer or is_provider):
            raise ValidationError({
                "booking": "You are not authorized to cancel this booking."
            })

        # Only these booking states permit a cancellation request.
        if booking.status not in (
            Booking.Status.PENDING,
            Booking.Status.ACCEPTED,
            Booking.Status.IN_PROGRESS,
        ):
            raise ValidationError({
                "booking": (
                    "This booking cannot be cancelled in its current state."
                )
            })

        # Prevent another unresolved cancellation request.
        pending_exists = BookingCancellation.objects.filter(
            booking=booking,
            status=BookingCancellation.Status.PENDING_REVIEW,
        ).exists()

        if pending_exists:
            raise ValidationError({
                "booking": (
                    "A cancellation request is already awaiting review."
                )
            })

        previous_status = booking.status

        # Bookings where work has not started can be cancelled immediately.
        if previous_status in (
            Booking.Status.PENDING,
            Booking.Status.ACCEPTED,
        ):
            cancellation = BookingCancellation.objects.create(
                booking=booking,
                requested_by=requester,
                reason=reason,
                status=BookingCancellation.Status.APPROVED,
                previous_booking_status=previous_status,
                review_note=(
                    "Automatically approved because work had not started."
                ),
            )

            booking.status = Booking.Status.CANCELLED
            booking.cancellation_reason = reason
            booking.save(
                update_fields=[
                    "status",
                    "cancellation_reason",
                    "updated_at",
                ]
            )

            return cancellation

        # Work has started. Admin review is required.
        cancellation = BookingCancellation.objects.create(
            booking=booking,
            requested_by=requester,
            reason=reason,
            status=BookingCancellation.Status.PENDING_REVIEW,
            previous_booking_status=previous_status,
        )

        # Temporarily mark the booking as disputed while the request
        # awaits administrative review.
        booking.status = Booking.Status.DISPUTED
        booking.save(
            update_fields=[
                "status",
                "updated_at",
            ]
        )

        return cancellation


def review_booking_cancellation(
    *,
    admin_user,
    cancellation_id,
    decision,
    review_note="",
):
    """
    Approve or reject a cancellation request awaiting admin review.

    Approval cancels the booking.
    Rejection restores the booking's previous status.

    This function does not initiate or approve any payment refund.
    """

    if not admin_user.is_staff and not admin_user.is_superuser:
        raise ValidationError({
            "admin": "Only authorized administrators can review cancellations."
        })

    if decision not in ("approve", "reject"):
        raise ValidationError({
            "decision": "Decision must be either 'approve' or 'reject'."
        })

    review_note = (review_note or "").strip()

    if len(review_note) > 5000:
        raise ValidationError({
            "review_note": "The review note is too long."
        })

    with transaction.atomic():

        # Read the booking ID first. The booking row is locked before
        # the cancellation row to maintain a consistent lock order.
        try:
            initial_cancellation = BookingCancellation.objects.get(
                pk=cancellation_id
            )
        except BookingCancellation.DoesNotExist:
            raise ValidationError({
                "cancellation": "The cancellation request does not exist."
            })

        try:
            booking = (
                Booking.objects
                .select_for_update()
                .get(pk=initial_cancellation.booking_id)
            )
        except Booking.DoesNotExist:
            raise ValidationError({
                "booking": "The associated booking does not exist."
            })

        try:
            cancellation = (
                BookingCancellation.objects
                .select_for_update()
                .get(pk=cancellation_id)
            )
        except BookingCancellation.DoesNotExist:
            raise ValidationError({
                "cancellation": "The cancellation request does not exist."
            })

        if cancellation.booking_id != booking.pk:
            raise ValidationError({
                "cancellation": "The cancellation request has changed."
            })

        if (
            cancellation.status
            != BookingCancellation.Status.PENDING_REVIEW
        ):
            raise ValidationError({
                "cancellation": (
                    "Only cancellation requests awaiting review can be reviewed."
                )
            })

        if booking.status != Booking.Status.DISPUTED:
            raise ValidationError({
                "booking": (
                    "The booking is not awaiting cancellation review."
                )
            })

        if decision == "approve":

            cancellation.status = BookingCancellation.Status.APPROVED

            booking.status = Booking.Status.CANCELLED
            booking.cancellation_reason = cancellation.reason

            booking.save(
                update_fields=[
                    "status",
                    "cancellation_reason",
                    "updated_at",
                ]
            )

        else:

            cancellation.status = BookingCancellation.Status.REJECTED

            # Restore the status that existed before the cancellation request.
            booking.status = cancellation.previous_booking_status

            booking.save(
                update_fields=[
                    "status",
                    "updated_at",
                ]
            )

        cancellation.reviewed_by = admin_user
        cancellation.review_note = review_note
        cancellation.reviewed_at = timezone.now()

        cancellation.save(
            update_fields=[
                "status",
                "reviewed_by",
                "review_note",
                "reviewed_at",
            ]
        )

        return cancellation
