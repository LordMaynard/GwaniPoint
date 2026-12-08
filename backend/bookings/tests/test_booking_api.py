
"""
API tests for GWANI POINT bookings.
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


class BookingAPITests(APITestCase):
    """
    Test customer booking API endpoints.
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

        self.provider_profile = ProviderProfile.objects.create(
            user=self.provider,
            business_name="Test Plumbing Services",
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

        self.booking_url = reverse("bookings:booking-list-create")

        self.booking_data = {
            "provider": self.provider.pk,
            "service": self.service.pk,
            "description": "Repair a leaking kitchen pipe.",
            "scheduled_date": (
                timezone.localdate() + timedelta(days=2)
            ).isoformat(),
            "scheduled_time": "10:00:00",
            "service_address": "Port Harcourt, Rivers State",
        }

        self.client.force_authenticate(user=self.customer)

    def create_quotation_listing(self):
        """
        Change the provider's listing to quotation-based pricing.
        """

        self.provider_listing.pricing_type = (
            ProviderService.PricingType.QUOTE
        )
        self.provider_listing.fixed_price_kobo = None
        self.provider_listing.save()

    def test_customer_can_create_fixed_price_booking(self):
        response = self.client.post(
            self.booking_url,
            self.booking_data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertEqual(Booking.objects.count(), 1)

        booking = Booking.objects.first()

        self.assertEqual(booking.customer, self.customer)
        self.assertEqual(booking.provider, self.provider)
        self.assertEqual(booking.service, self.service)

        self.assertEqual(
            booking.agreed_price_kobo,
            500000,
        )

        self.assertIsNone(
            booking.proposed_price_kobo,
        )

        self.assertEqual(
            booking.status,
            Booking.Status.PENDING,
        )

    def test_customer_cannot_override_fixed_price(self):
        """
        Customers cannot choose their own price for fixed-price services.
        """

        booking_data = {
            **self.booking_data,
            "proposed_price_kobo": 999999,
            "agreed_price_kobo": 100,
        }

        response = self.client.post(
            self.booking_url,
            booking_data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        booking = Booking.objects.get()

        self.assertEqual(
            booking.agreed_price_kobo,
            500000,
        )

        self.assertIsNone(
            booking.proposed_price_kobo,
        )

    def test_customer_can_create_quotation_booking(self):
        """
        Customers can submit a proposed price for quotation services.
        """

        self.create_quotation_listing()

        booking_data = {
            **self.booking_data,
            "proposed_price_kobo": 750000,
        }

        response = self.client.post(
            self.booking_url,
            booking_data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        booking = Booking.objects.get()

        self.assertEqual(
            booking.proposed_price_kobo,
            750000,
        )

        self.assertIsNone(
            booking.agreed_price_kobo,
        )

        self.assertEqual(
            booking.status,
            Booking.Status.PENDING,
        )

    def test_quotation_booking_requires_proposed_price(self):
        """
        Quotation bookings cannot be created without a proposed price.
        """

        self.create_quotation_listing()

        response = self.client.post(
            self.booking_url,
            self.booking_data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(Booking.objects.count(), 0)

    def test_quotation_booking_rejects_zero_proposed_price(self):
        """
        A proposed quotation price must be greater than zero.
        """

        self.create_quotation_listing()

        booking_data = {
            **self.booking_data,
            "proposed_price_kobo": 0,
        }

        response = self.client.post(
            self.booking_url,
            booking_data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(Booking.objects.count(), 0)

    def test_customer_can_view_own_bookings(self):
        booking = Booking.objects.create(
            customer=self.customer,
            provider=self.provider,
            service=self.service,
            description="Repair a leaking kitchen pipe.",
            scheduled_date=timezone.localdate() + timedelta(days=2),
            scheduled_time="10:00",
            service_address="Port Harcourt, Rivers State",
            agreed_price_kobo=500000,
        )

        response = self.client.get(self.booking_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["id"], booking.pk)

    def test_customer_can_view_booking_details(self):
        booking = Booking.objects.create(
            customer=self.customer,
            provider=self.provider,
            service=self.service,
            description="Repair a leaking kitchen pipe.",
            scheduled_date=timezone.localdate() + timedelta(days=2),
            scheduled_time="10:00",
            service_address="Port Harcourt, Rivers State",
            agreed_price_kobo=500000,
        )

        response = self.client.get(
            reverse(
                "bookings:booking-detail",
                kwargs={"booking_id": booking.pk},
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(response.data["id"], booking.pk)

    def test_customer_cannot_view_another_customers_booking(self):
        another_customer = User.objects.create_user(
            email="anothercustomer@example.com",
            password="TestPassword123!",
            role=User.Role.CUSTOMER,
        )

        booking = Booking.objects.create(
            customer=another_customer,
            provider=self.provider,
            service=self.service,
            description="Repair a leaking kitchen pipe.",
            scheduled_date=timezone.localdate() + timedelta(days=2),
            scheduled_time="10:00",
            service_address="Port Harcourt, Rivers State",
            agreed_price_kobo=500000,
        )

        response = self.client.get(
            reverse(
                "bookings:booking-detail",
                kwargs={"booking_id": booking.pk},
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_unauthenticated_user_cannot_create_booking(self):
        self.client.force_authenticate(user=None)

        response = self.client.post(
            self.booking_url,
            self.booking_data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_unauthenticated_user_cannot_view_bookings(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(self.booking_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_customer_cannot_submit_booking_for_unapproved_provider(self):
        self.provider_profile.verification_status = (
            ProviderProfile.VerificationStatus.PENDING
        )
        self.provider_profile.save()

        response = self.client.post(
            self.booking_url,
            self.booking_data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(Booking.objects.count(), 0)

    def test_customer_cannot_book_inactive_provider_service(self):
        self.provider_listing.is_active = False
        self.provider_listing.save()

        response = self.client.post(
            self.booking_url,
            self.booking_data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(Booking.objects.count(), 0)

    def test_customer_cannot_book_inactive_catalogue_service(self):
        self.service.is_active = False
        self.service.save()

        response = self.client.post(
            self.booking_url,
            self.booking_data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(Booking.objects.count(), 0)

    def test_customer_cannot_book_unavailable_provider(self):
        self.provider_profile.is_available = False
        self.provider_profile.save()

        response = self.client.post(
            self.booking_url,
            self.booking_data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(Booking.objects.count(), 0)
