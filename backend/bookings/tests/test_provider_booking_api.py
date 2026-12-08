
"""
API tests for GWANI POINT provider booking management.
"""

from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from bookings.models import Booking
from catalog.models import Service, ServiceCategory
from providers.models import ProviderProfile, ProviderService


class ProviderBookingAPITests(APITestCase):
    """
    Test provider booking endpoints and access restrictions.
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

        self.provider_profile = ProviderProfile.objects.create(
            user=self.provider,
            business_name="Test Plumbing Services",
            verification_status=(
                ProviderProfile.VerificationStatus.APPROVED
            ),
            is_available=True,
        )

        ProviderProfile.objects.create(
            user=self.other_provider,
            business_name="Other Plumbing Services",
            verification_status=(
                ProviderProfile.VerificationStatus.APPROVED
            ),
            is_available=True,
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

        self.provider_listing = ProviderService.objects.create(
            provider=self.provider_profile,
            service=self.service,
            pricing_type=ProviderService.PricingType.FIXED,
            fixed_price_kobo=500000,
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
        )

        self.provider_list_url = reverse(
            "bookings:provider-booking-list"
        )

        self.provider_detail_url = reverse(
            "bookings:provider-booking-detail",
            kwargs={"booking_id": self.booking.pk},
        )

        self.accept_url = reverse(
            "bookings:provider-booking-accept",
            kwargs={"booking_id": self.booking.pk},
        )

        self.reject_url = reverse(
            "bookings:provider-booking-reject",
            kwargs={"booking_id": self.booking.pk},
        )

        self.client.force_authenticate(user=self.provider)

    def create_quotation_booking(self):
        """
        Create a pending quotation-based booking.
        """

        self.provider_listing.pricing_type = (
            ProviderService.PricingType.QUOTE
        )
        self.provider_listing.fixed_price_kobo = None
        self.provider_listing.save()

        return Booking.objects.create(
            customer=self.customer,
            provider=self.provider,
            service=self.service,
            description="Repair a leaking kitchen pipe.",
            scheduled_date=(
                timezone.localdate() + timedelta(days=2)
            ),
            scheduled_time="10:00",
            service_address="Port Harcourt, Rivers State",
            proposed_price_kobo=750000,
            agreed_price_kobo=None,
        )

    def test_provider_can_view_assigned_bookings(self):
        response = self.client.get(self.provider_list_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["id"],
            self.booking.pk,
        )

    def test_provider_can_view_assigned_booking_details(self):
        response = self.client.get(self.provider_detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["id"],
            self.booking.pk,
        )

    def test_provider_can_accept_fixed_price_booking(self):
        response = self.client.post(self.accept_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.ACCEPTED,
        )

        self.assertEqual(
            self.booking.agreed_price_kobo,
            500000,
        )

    def test_provider_can_accept_quotation_at_proposed_price(self):
        quotation_booking = self.create_quotation_booking()

        accept_url = reverse(
            "bookings:provider-booking-accept",
            kwargs={"booking_id": quotation_booking.pk},
        )

        response = self.client.post(
            accept_url,
            {"agreed_price_kobo": 750000},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        quotation_booking.refresh_from_db()

        self.assertEqual(
            quotation_booking.status,
            Booking.Status.ACCEPTED,
        )

        self.assertEqual(
            quotation_booking.proposed_price_kobo,
            750000,
        )

        self.assertEqual(
            quotation_booking.agreed_price_kobo,
            750000,
        )

    def test_provider_cannot_accept_quotation_without_confirming_price(self):
        quotation_booking = self.create_quotation_booking()

        accept_url = reverse(
            "bookings:provider-booking-accept",
            kwargs={"booking_id": quotation_booking.pk},
        )

        response = self.client.post(accept_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        quotation_booking.refresh_from_db()

        self.assertEqual(
            quotation_booking.status,
            Booking.Status.PENDING,
        )

        self.assertIsNone(
            quotation_booking.agreed_price_kobo,
        )

    def test_provider_cannot_accept_quotation_at_different_price(self):
        quotation_booking = self.create_quotation_booking()

        accept_url = reverse(
            "bookings:provider-booking-accept",
            kwargs={"booking_id": quotation_booking.pk},
        )

        response = self.client.post(
            accept_url,
            {"agreed_price_kobo": 800000},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        quotation_booking.refresh_from_db()

        self.assertEqual(
            quotation_booking.status,
            Booking.Status.PENDING,
        )

        self.assertIsNone(
            quotation_booking.agreed_price_kobo,
        )

    def test_provider_can_reject_booking(self):
        response = self.client.post(
            self.reject_url,
            {
                "reason": "I am unavailable on the requested date."
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.REJECTED,
        )

        self.assertEqual(
            self.booking.rejection_reason,
            "I am unavailable on the requested date.",
        )

    def test_provider_cannot_accept_another_providers_booking(self):
        self.booking.provider = self.other_provider
        self.booking.save()

        response = self.client.post(self.accept_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_provider_cannot_reject_another_providers_booking(self):
        self.booking.provider = self.other_provider
        self.booking.save()

        response = self.client.post(
            self.reject_url,
            {"reason": "Not my booking."},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_customer_cannot_view_provider_booking_list(self):
        self.client.force_authenticate(user=self.customer)

        response = self.client.get(self.provider_list_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(len(response.data), 0)

    def test_customer_cannot_view_provider_booking_details(self):
        self.client.force_authenticate(user=self.customer)

        response = self.client.get(self.provider_detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_customer_cannot_accept_booking(self):
        self.client.force_authenticate(user=self.customer)

        response = self.client.post(self.accept_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_customer_cannot_reject_booking(self):
        self.client.force_authenticate(user=self.customer)

        response = self.client.post(
            self.reject_url,
            {"reason": "Not a provider."},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_unauthenticated_user_cannot_view_provider_bookings(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(self.provider_list_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_unauthenticated_user_cannot_accept_booking(self):
        self.client.force_authenticate(user=None)

        response = self.client.post(self.accept_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_provider_cannot_reject_booking_without_reason(self):
        response = self.client.post(
            self.reject_url,
            {"reason": ""},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.PENDING,
        )

    def test_provider_cannot_accept_already_accepted_booking(self):
        self.booking.status = Booking.Status.ACCEPTED
        self.booking.save()

        response = self.client.post(self.accept_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_provider_cannot_reject_already_rejected_booking(self):
        self.booking.status = Booking.Status.REJECTED
        self.booking.save()

        response = self.client.post(
            self.reject_url,
            {"reason": "Another rejection."},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
