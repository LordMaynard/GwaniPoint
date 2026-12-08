
"""
Tests for GWANI POINT booking cancellation services.
"""

from datetime import date, time

from django.core.exceptions import ValidationError
from django.test import TestCase

from accounts.models import User
from bookings.models import Booking, BookingCancellation
from bookings.services.booking_cancellation_service import (
    request_booking_cancellation,
    review_booking_cancellation,
)
from catalog.models import Service, ServiceCategory


class BookingCancellationServiceTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.customer = User.objects.create_user(
            email="customer@example.com",
            password="StrongPassword123!",
            role=User.Role.CUSTOMER,
        )

        cls.other_customer = User.objects.create_user(
            email="othercustomer@example.com",
            password="StrongPassword123!",
            role=User.Role.CUSTOMER,
        )

        cls.provider = User.objects.create_user(
            email="provider@example.com",
            password="StrongPassword123!",
            role=User.Role.PROVIDER,
        )

        cls.other_provider = User.objects.create_user(
            email="otherprovider@example.com",
            password="StrongPassword123!",
            role=User.Role.PROVIDER,
        )

        cls.admin = User.objects.create_user(
            email="admin@example.com",
            password="StrongPassword123!",
            role=User.Role.CUSTOMER,
        )

        cls.admin.is_staff = True
        cls.admin.save(update_fields=["is_staff"])

        cls.category = ServiceCategory.objects.create(
            name="Repairs",
            slug="repairs",
        )

        cls.service = Service.objects.create(
            category=cls.category,
            name="Generator Repair",
            slug="generator-repair",
        )

    def create_booking(self, status=Booking.Status.PENDING):
        return Booking.objects.create(
            customer=self.customer,
            provider=self.provider,
            service=self.service,
            description="Generator needs repair.",
            scheduled_date=date(2027, 1, 15),
            scheduled_time=time(10, 0),
            service_address="Port Harcourt, Rivers State",
            agreed_price_kobo=500000,
            status=status,
        )

    def request_cancellation(
        self,
        requester=None,
        booking=None,
        reason="I can no longer proceed with this booking.",
    ):
        return request_booking_cancellation(
            requester=requester or self.customer,
            booking_id=booking.pk,
            reason=reason,
        )

    # ---------------------------------------------------------
    # Automatic cancellation tests
    # ---------------------------------------------------------

    def test_customer_can_cancel_pending_booking(self):
        booking = self.create_booking()

        cancellation = self.request_cancellation(booking=booking)

        booking.refresh_from_db()

        self.assertEqual(
            booking.status,
            Booking.Status.CANCELLED,
        )

        self.assertEqual(
            cancellation.status,
            BookingCancellation.Status.APPROVED,
        )

        self.assertEqual(
            cancellation.requested_by,
            self.customer,
        )

        self.assertEqual(
            cancellation.previous_booking_status,
            Booking.Status.PENDING,
        )

        self.assertIsNone(cancellation.reviewed_by)
        self.assertIsNone(cancellation.reviewed_at)

        self.assertEqual(
            booking.cancellation_reason,
            cancellation.reason,
        )

    def test_provider_can_cancel_accepted_booking(self):
        booking = self.create_booking(
            status=Booking.Status.ACCEPTED
        )

        cancellation = self.request_cancellation(
            requester=self.provider,
            booking=booking,
        )

        booking.refresh_from_db()

        self.assertEqual(
            booking.status,
            Booking.Status.CANCELLED,
        )

        self.assertEqual(
            cancellation.status,
            BookingCancellation.Status.APPROVED,
        )

        self.assertEqual(
            cancellation.requested_by,
            self.provider,
        )

        self.assertEqual(
            cancellation.previous_booking_status,
            Booking.Status.ACCEPTED,
        )

    # ---------------------------------------------------------
    # Administrative review workflow tests
    # ---------------------------------------------------------

    def test_in_progress_cancellation_requires_admin_review(self):
        booking = self.create_booking(
            status=Booking.Status.IN_PROGRESS
        )

        cancellation = self.request_cancellation(booking=booking)

        booking.refresh_from_db()

        self.assertEqual(
            booking.status,
            Booking.Status.DISPUTED,
        )

        self.assertEqual(
            cancellation.status,
            BookingCancellation.Status.PENDING_REVIEW,
        )

        self.assertEqual(
            cancellation.previous_booking_status,
            Booking.Status.IN_PROGRESS,
        )

        self.assertIsNone(cancellation.reviewed_by)
        self.assertIsNone(cancellation.reviewed_at)

    def test_admin_can_approve_in_progress_cancellation(self):
        booking = self.create_booking(
            status=Booking.Status.IN_PROGRESS
        )

        cancellation = self.request_cancellation(booking=booking)

        reviewed_cancellation = review_booking_cancellation(
            admin_user=self.admin,
            cancellation_id=cancellation.pk,
            decision="approve",
            review_note="Cancellation approved after review.",
        )

        booking.refresh_from_db()
        reviewed_cancellation.refresh_from_db()

        self.assertEqual(
            booking.status,
            Booking.Status.CANCELLED,
        )

        self.assertEqual(
            reviewed_cancellation.status,
            BookingCancellation.Status.APPROVED,
        )

        self.assertEqual(
            reviewed_cancellation.reviewed_by,
            self.admin,
        )

        self.assertIsNotNone(reviewed_cancellation.reviewed_at)

        self.assertEqual(
            reviewed_cancellation.review_note,
            "Cancellation approved after review.",
        )

        self.assertEqual(
            booking.cancellation_reason,
            cancellation.reason,
        )

    def test_admin_can_reject_and_restore_booking_status(self):
        booking = self.create_booking(
            status=Booking.Status.IN_PROGRESS
        )

        cancellation = self.request_cancellation(booking=booking)

        reviewed_cancellation = review_booking_cancellation(
            admin_user=self.admin,
            cancellation_id=cancellation.pk,
            decision="reject",
            review_note="Cancellation request rejected.",
        )

        booking.refresh_from_db()
        reviewed_cancellation.refresh_from_db()

        self.assertEqual(
            booking.status,
            Booking.Status.IN_PROGRESS,
        )

        self.assertEqual(
            reviewed_cancellation.status,
            BookingCancellation.Status.REJECTED,
        )

        self.assertEqual(
            reviewed_cancellation.reviewed_by,
            self.admin,
        )

        self.assertIsNotNone(reviewed_cancellation.reviewed_at)

        self.assertEqual(
            reviewed_cancellation.review_note,
            "Cancellation request rejected.",
        )

        self.assertFalse(booking.cancellation_reason)

    # ---------------------------------------------------------
    # Authorization tests
    # ---------------------------------------------------------

    def test_another_customer_cannot_cancel_booking(self):
        booking = self.create_booking()

        with self.assertRaises(ValidationError):
            self.request_cancellation(
                requester=self.other_customer,
                booking=booking,
            )

        self.assertEqual(
            BookingCancellation.objects.count(),
            0,
        )

    def test_another_provider_cannot_cancel_booking(self):
        booking = self.create_booking(
            status=Booking.Status.ACCEPTED
        )

        with self.assertRaises(ValidationError):
            self.request_cancellation(
                requester=self.other_provider,
                booking=booking,
            )

        self.assertEqual(
            BookingCancellation.objects.count(),
            0,
        )

    def test_non_admin_cannot_review_cancellation(self):
        booking = self.create_booking(
            status=Booking.Status.IN_PROGRESS
        )

        cancellation = self.request_cancellation(booking=booking)

        with self.assertRaises(ValidationError):
            review_booking_cancellation(
                admin_user=self.customer,
                cancellation_id=cancellation.pk,
                decision="approve",
            )

        cancellation.refresh_from_db()

        self.assertEqual(
            cancellation.status,
            BookingCancellation.Status.PENDING_REVIEW,
        )

    # ---------------------------------------------------------
    # Invalid cancellation tests
    # ---------------------------------------------------------

    def test_completed_booking_cannot_be_cancelled(self):
        booking = self.create_booking(
            status=Booking.Status.COMPLETED
        )

        with self.assertRaises(ValidationError):
            self.request_cancellation(booking=booking)

        self.assertEqual(
            BookingCancellation.objects.count(),
            0,
        )

    def test_rejected_booking_cannot_be_cancelled(self):
        booking = self.create_booking(
            status=Booking.Status.REJECTED
        )

        with self.assertRaises(ValidationError):
            self.request_cancellation(booking=booking)

    def test_already_cancelled_booking_cannot_be_cancelled_again(self):
        booking = self.create_booking(
            status=Booking.Status.CANCELLED
        )

        with self.assertRaises(ValidationError):
            self.request_cancellation(booking=booking)

    def test_disputed_booking_cannot_receive_another_cancellation(self):
        booking = self.create_booking(
            status=Booking.Status.IN_PROGRESS
        )

        self.request_cancellation(booking=booking)

        with self.assertRaises(ValidationError):
            self.request_cancellation(booking=booking)

        self.assertEqual(
            BookingCancellation.objects.count(),
            1,
        )

    def test_empty_cancellation_reason_is_rejected(self):
        booking = self.create_booking()

        with self.assertRaises(ValidationError):
            self.request_cancellation(
                booking=booking,
                reason="   ",
            )

        self.assertEqual(
            BookingCancellation.objects.count(),
            0,
        )

    def test_admin_cannot_review_same_request_twice(self):
        booking = self.create_booking(
            status=Booking.Status.IN_PROGRESS
        )

        cancellation = self.request_cancellation(booking=booking)

        review_booking_cancellation(
            admin_user=self.admin,
            cancellation_id=cancellation.pk,
            decision="approve",
        )

        with self.assertRaises(ValidationError):
            review_booking_cancellation(
                admin_user=self.admin,
                cancellation_id=cancellation.pk,
                decision="reject",
            )
