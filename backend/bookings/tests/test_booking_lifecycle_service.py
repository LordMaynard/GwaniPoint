
"""
Tests for GWANI POINT booking lifecycle services.
"""

from datetime import date, time

from django.core.exceptions import ValidationError
from django.test import TestCase

from accounts.models import User
from bookings.models import Booking
from bookings.services.booking_lifecycle_service import (
    start_booking,
    complete_booking,
)
from catalog.models import Service, ServiceCategory


class BookingLifecycleServiceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.customer = User.objects.create_user(
            email="customer@example.com",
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

        cls.category = ServiceCategory.objects.create(
            name="Repairs",
            slug="repairs",
        )

        cls.service = Service.objects.create(
            category=cls.category,
            name="Generator Repair",
            slug="generator-repair",
        )

    def create_booking(self, status=Booking.Status.ACCEPTED):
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

    def test_assigned_provider_can_start_accepted_booking(self):
        booking = self.create_booking()

        updated_booking = start_booking(
            provider=self.provider,
            booking_id=booking.pk,
        )

        booking.refresh_from_db()

        self.assertEqual(
            updated_booking.status,
            Booking.Status.IN_PROGRESS,
        )
        self.assertEqual(
            booking.status,
            Booking.Status.IN_PROGRESS,
        )

    def test_assigned_provider_can_complete_in_progress_booking(self):
        booking = self.create_booking(
            status=Booking.Status.IN_PROGRESS
        )

        updated_booking = complete_booking(
            provider=self.provider,
            booking_id=booking.pk,
        )

        booking.refresh_from_db()

        self.assertEqual(
            updated_booking.status,
            Booking.Status.COMPLETED,
        )
        self.assertEqual(
            booking.status,
            Booking.Status.COMPLETED,
        )

    def test_customer_cannot_start_booking(self):
        booking = self.create_booking()

        with self.assertRaises(ValidationError):
            start_booking(
                provider=self.customer,
                booking_id=booking.pk,
            )

    def test_customer_cannot_complete_booking(self):
        booking = self.create_booking(
            status=Booking.Status.IN_PROGRESS
        )

        with self.assertRaises(ValidationError):
            complete_booking(
                provider=self.customer,
                booking_id=booking.pk,
            )

    def test_other_provider_cannot_start_booking(self):
        booking = self.create_booking()

        with self.assertRaises(ValidationError):
            start_booking(
                provider=self.other_provider,
                booking_id=booking.pk,
            )

    def test_other_provider_cannot_complete_booking(self):
        booking = self.create_booking(
            status=Booking.Status.IN_PROGRESS
        )

        with self.assertRaises(ValidationError):
            complete_booking(
                provider=self.other_provider,
                booking_id=booking.pk,
            )

    def test_pending_booking_cannot_be_started(self):
        booking = self.create_booking(
            status=Booking.Status.PENDING
        )

        with self.assertRaises(ValidationError):
            start_booking(
                provider=self.provider,
                booking_id=booking.pk,
            )

    def test_accepted_booking_cannot_be_completed_directly(self):
        booking = self.create_booking()

        with self.assertRaises(ValidationError):
            complete_booking(
                provider=self.provider,
                booking_id=booking.pk,
            )

    def test_completed_booking_cannot_be_completed_again(self):
        booking = self.create_booking(
            status=Booking.Status.COMPLETED
        )

        with self.assertRaises(ValidationError):
            complete_booking(
                provider=self.provider,
                booking_id=booking.pk,
            )
