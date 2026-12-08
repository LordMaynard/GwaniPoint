
"""
Tests for GWANI POINT booking business logic.
"""

from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from accounts.models import User
from bookings.models import Booking
from bookings.services.booking_service import create_booking
from catalog.models import Service, ServiceCategory
from providers.models import ProviderProfile, ProviderService


class BookingServiceTests(TestCase):
    """
    Test booking creation and business validation.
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

        self.booking_data = {
            "customer": self.customer,
            "provider": self.provider,
            "service": self.service,
            "description": "Repair a leaking kitchen pipe.",
            "scheduled_date": (
                timezone.localdate() + timedelta(days=2)
            ),
            "scheduled_time": "10:00",
            "service_address": "Port Harcourt, Rivers State",
        }

    def create_test_booking(self, **overrides):
        """
        Helper method for creating test bookings.
        """

        data = {
            **self.booking_data,
            **overrides,
        }

        return create_booking(**data)

    def test_create_fixed_price_booking_successfully(self):
        """
        Fixed-price bookings must use the provider's listed price.
        """

        booking = self.create_test_booking(
            proposed_price_kobo=999999,
        )

        self.assertIsInstance(booking, Booking)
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

    def test_fixed_price_booking_does_not_require_submitted_price(self):
        """
        Customers do not need to submit a price for fixed-price services.
        """

        booking = self.create_test_booking()

        self.assertEqual(
            booking.agreed_price_kobo,
            500000,
        )

        self.assertIsNone(
            booking.proposed_price_kobo,
        )

    def test_create_quotation_booking_successfully(self):
        """
        Quotation bookings store a proposed price without
        treating it as an agreed price.
        """

        self.provider_listing.pricing_type = (
            ProviderService.PricingType.QUOTE
        )

        self.provider_listing.fixed_price_kobo = None
        self.provider_listing.save()

        booking = self.create_test_booking(
            proposed_price_kobo=750000,
        )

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
        Quotation-based bookings must receive a proposed price.
        """

        self.provider_listing.pricing_type = (
            ProviderService.PricingType.QUOTE
        )

        self.provider_listing.fixed_price_kobo = None
        self.provider_listing.save()

        with self.assertRaises(ValidationError):
            self.create_test_booking()

    def test_reject_unapproved_provider(self):
        """
        Unapproved providers cannot receive bookings.
        """

        self.provider_profile.verification_status = (
            ProviderProfile.VerificationStatus.PENDING
        )

        self.provider_profile.save()

        with self.assertRaises(ValidationError):
            self.create_test_booking()

    def test_reject_unavailable_provider(self):
        """
        Unavailable providers cannot receive bookings.
        """

        self.provider_profile.is_available = False
        self.provider_profile.save()

        with self.assertRaises(ValidationError):
            self.create_test_booking()

    def test_reject_inactive_catalogue_service(self):
        """
        Administrators can deactivate services in the catalogue.
        """

        self.service.is_active = False
        self.service.save()

        with self.assertRaises(ValidationError):
            self.create_test_booking()

    def test_reject_inactive_provider_listing(self):
        """
        Inactive provider listings cannot receive bookings.
        """

        self.provider_listing.is_active = False
        self.provider_listing.save()

        with self.assertRaises(ValidationError):
            self.create_test_booking()

    def test_reject_non_provider_account(self):
        """
        A customer account cannot be selected as a provider.
        """

        with self.assertRaises(ValidationError):
            self.create_test_booking(
                provider=self.customer,
            )

    def test_reject_provider_without_profile(self):
        """
        Provider accounts must have a provider profile.
        """

        provider_without_profile = User.objects.create_user(
            email="anotherprovider@example.com",
            password="TestPassword123!",
            role=User.Role.PROVIDER,
        )

        with self.assertRaises(ValidationError):
            self.create_test_booking(
                provider=provider_without_profile,
            )

    def test_reject_provider_creating_customer_booking(self):
        """
        Provider accounts cannot create customer bookings.
        """

        with self.assertRaises(ValidationError):
            self.create_test_booking(
                customer=self.provider,
            )

    def test_reject_customer_booking_their_own_provider_account(self):
        """
        A user cannot book their own provider account.
        """

        with self.assertRaises(ValidationError):
            self.create_test_booking(
                customer=self.provider,
            )

    def test_reject_zero_quotation_price(self):
        """
        A quotation price must be greater than zero.
        """

        self.provider_listing.pricing_type = (
            ProviderService.PricingType.QUOTE
        )

        self.provider_listing.fixed_price_kobo = None
        self.provider_listing.save()

        with self.assertRaises(ValidationError):
            self.create_test_booking(
                proposed_price_kobo=0,
            )

    def test_reject_booking_for_inactive_provider_listing(self):
        """
        A provider cannot receive a booking for an inactive listing.
        """

        self.provider_listing.is_active = False
        self.provider_listing.save()

        with self.assertRaises(ValidationError):
            self.create_test_booking()

    def test_booking_is_saved_in_database(self):
        """
        Successfully created bookings must persist in the database.
        """

        booking = self.create_test_booking()

        self.assertTrue(
            Booking.objects.filter(pk=booking.pk).exists()
        )
