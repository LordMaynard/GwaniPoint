
"""
API tests for the GWANI POINT booking lifecycle endpoints.
"""

from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from bookings.models import Booking
from catalog.models import Service, ServiceCategory


class BookingLifecycleAPITests(APITestCase):
    """
    Test provider start and completion booking endpoints.
    """

    def setUp(self):
        self.customer = User.objects.create_user(
            email="customer@example.com",
            password="TestPassword123!",
            role=User.Role.CUSTOMER,
        )

        self.provider = User.objects.create_user(
            email="provider@example.com",
            password="TestPassword123!",
            role=User.Role.PROVIDER,
        )

        self.other_provider = User.objects.create_user(
            email="otherprovider@example.com",
            password="TestPassword123!",
            role=User.Role.PROVIDER,
        )

        self.category = ServiceCategory.objects.create(
            name="Plumbing",
            slug="plumbing",
            description="Plumbing services.",
        )

        self.service = Service.objects.create(
            category=self.category,
            name="Pipe Repair",
            slug="pipe-repair",
            description="Professional pipe repair services.",
            is_active=True,
        )

        self.booking = Booking.objects.create(
            customer=self.customer,
            provider=self.provider,
            service=self.service,
            description="Repair a leaking kitchen pipe.",
            scheduled_date=(
                timezone.localdate() + timedelta(days=2)
            ),
            scheduled_time="10:00",
            service_address="Port Harcourt, Rivers State",
            agreed_price_kobo=500000,
            status=Booking.Status.ACCEPTED,
        )

        self.start_url = reverse(
            "bookings:provider-booking-start",
            kwargs={"booking_id": self.booking.pk},
        )

        self.complete_url = reverse(
            "bookings:provider-booking-complete",
            kwargs={"booking_id": self.booking.pk},
        )

        self.client.force_authenticate(user=self.provider)

    def test_provider_can_start_accepted_booking(self):
        response = self.client.post(self.start_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.IN_PROGRESS,
        )

        self.assertEqual(
            response.data["status"],
            Booking.Status.IN_PROGRESS,
        )

    def test_provider_can_complete_in_progress_booking(self):
        self.booking.status = Booking.Status.IN_PROGRESS
        self.booking.save()

        response = self.client.post(self.complete_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.COMPLETED,
        )

        self.assertEqual(
            response.data["status"],
            Booking.Status.COMPLETED,
        )

    def test_customer_cannot_start_booking(self):
        self.client.force_authenticate(user=self.customer)

        response = self.client.post(self.start_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.ACCEPTED,
        )

    def test_customer_cannot_complete_booking(self):
        self.booking.status = Booking.Status.IN_PROGRESS
        self.booking.save()

        self.client.force_authenticate(user=self.customer)

        response = self.client.post(self.complete_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.IN_PROGRESS,
        )

    def test_provider_cannot_start_another_providers_booking(self):
        self.booking.provider = self.other_provider
        self.booking.save()

        response = self.client.post(self.start_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_provider_cannot_complete_another_providers_booking(self):
        self.booking.provider = self.other_provider
        self.booking.status = Booking.Status.IN_PROGRESS
        self.booking.save()

        response = self.client.post(self.complete_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_provider_cannot_start_pending_booking(self):
        self.booking.status = Booking.Status.PENDING
        self.booking.save()

        response = self.client.post(self.start_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.PENDING,
        )

    def test_provider_cannot_complete_accepted_booking_directly(self):
        response = self.client.post(self.complete_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.ACCEPTED,
        )

    def test_unauthenticated_user_cannot_start_booking(self):
        self.client.force_authenticate(user=None)

        response = self.client.post(self.start_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_unauthenticated_user_cannot_complete_booking(self):
        self.booking.status = Booking.Status.IN_PROGRESS
        self.booking.save()

        self.client.force_authenticate(user=None)

        response = self.client.post(self.complete_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
