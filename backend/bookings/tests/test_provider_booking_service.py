
"""
Tests for provider booking management business logic.
"""

from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from accounts.models import User
from bookings.models import Booking
from bookings.services.booking_service import (
    accept_booking,
    create_booking,
    reject_booking,
)
from catalog.models import Service, ServiceCategory
from providers.models import ProviderProfile, ProviderService


class ProviderBookingServiceTests(TestCase):
    """
    Test provider actions on customer bookings.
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

        self.booking = create_booking(
            customer=self.customer,
            provider=self.provider,
            service=self.service,
            description="Repair a leaking kitchen pipe.",
            scheduled_date=(
                timezone.localdate() + timedelta(days=2)
            ),
            scheduled_time="10:00",
            service_address="Port Harcourt, Rivers State",
        )

    def create_quotation_booking(self):
        """
        Create a booking that requires a quotation.
        """

        self.provider_listing.pricing_type = (
            ProviderService.PricingType.QUOTE
        )
        self.provider_listing.fixed_price_kobo = None
        self.provider_listing.save()

        return create_booking(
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
        )

    def test_provider_can_accept_fixed_price_booking(self):
        """
        The assigned provider can accept a fixed-price booking.
        """

        booking = accept_booking(
            provider=self.provider,
            booking_id=self.booking.pk,
        )

        self.assertEqual(
            booking.status,
            Booking.Status.ACCEPTED,
        )

        self.assertEqual(
            booking.agreed_price_kobo,
            500000,
        )

    def test_provider_can_accept_quotation_booking(self):
        """
        The provider can accept a quotation booking by confirming
        the customer's proposed price.
        """

        booking = self.create_quotation_booking()

        accepted_booking = accept_booking(
            provider=self.provider,
            booking_id=booking.pk,
            agreed_price_kobo=750000,
        )

        self.assertEqual(
            accepted_booking.status,
            Booking.Status.ACCEPTED,
        )

        self.assertEqual(
            accepted_booking.proposed_price_kobo,
            750000,
        )

        self.assertEqual(
            accepted_booking.agreed_price_kobo,
            750000,
        )

    def test_quotation_booking_cannot_be_accepted_without_price(self):
        """
        A provider must confirm the proposed price before acceptance.
        """

        booking = self.create_quotation_booking()

        with self.assertRaises(ValidationError):
            accept_booking(
                provider=self.provider,
                booking_id=booking.pk,
            )

        booking.refresh_from_db()

        self.assertEqual(
            booking.status,
            Booking.Status.PENDING,
        )

        self.assertIsNone(
            booking.agreed_price_kobo,
        )

    def test_quotation_booking_cannot_be_accepted_with_different_price(self):
        """
        The provider cannot change the customer's proposed price
        during acceptance.
        """

        booking = self.create_quotation_booking()

        with self.assertRaises(ValidationError):
            accept_booking(
                provider=self.provider,
                booking_id=booking.pk,
                agreed_price_kobo=800000,
            )

        booking.refresh_from_db()

        self.assertEqual(
            booking.status,
            Booking.Status.PENDING,
        )

        self.assertIsNone(
            booking.agreed_price_kobo,
        )

    def test_provider_can_reject_pending_booking(self):
        """
        The assigned provider can reject a pending booking.
        """

        booking = reject_booking(
            provider=self.provider,
            booking_id=self.booking.pk,
            reason="I am unavailable on the requested date.",
        )

        self.assertEqual(
            booking.status,
            Booking.Status.REJECTED,
        )

        self.assertEqual(
            booking.rejection_reason,
            "I am unavailable on the requested date.",
        )

    def test_other_provider_cannot_accept_booking(self):
        """
        A provider cannot accept another provider's booking.
        """

        with self.assertRaises(ValidationError):
            accept_booking(
                provider=self.other_provider,
                booking_id=self.booking.pk,
            )

    def test_other_provider_cannot_reject_booking(self):
        """
        A provider cannot reject another provider's booking.
        """

        with self.assertRaises(ValidationError):
            reject_booking(
                provider=self.other_provider,
                booking_id=self.booking.pk,
                reason="Not my booking.",
            )

    def test_provider_cannot_accept_already_accepted_booking(self):
        """
        Only pending bookings can be accepted.
        """

        self.booking.status = Booking.Status.ACCEPTED
        self.booking.save()

        with self.assertRaises(ValidationError):
            accept_booking(
                provider=self.provider,
                booking_id=self.booking.pk,
            )

    def test_provider_cannot_reject_already_rejected_booking(self):
        """
        A rejected booking cannot be rejected again.
        """

        self.booking.status = Booking.Status.REJECTED
        self.booking.save()

        with self.assertRaises(ValidationError):
            reject_booking(
                provider=self.provider,
                booking_id=self.booking.pk,
                reason="Another rejection.",
            )

    def test_rejection_requires_a_reason(self):
        """
        Providers must explain why they reject a booking.
        """

        with self.assertRaises(ValidationError):
            reject_booking(
                provider=self.provider,
                booking_id=self.booking.pk,
                reason="",
            )

    def test_customer_cannot_accept_booking_as_provider(self):
        """
        Customer accounts cannot perform provider actions.
        """

        with self.assertRaises(ValidationError):
            accept_booking(
                provider=self.customer,
                booking_id=self.booking.pk,
            )

    def test_customer_cannot_reject_booking_as_provider(self):
        """
        Customer accounts cannot reject bookings as providers.
        """

        with self.assertRaises(ValidationError):
            reject_booking(
                provider=self.customer,
                booking_id=self.booking.pk,
                reason="Not a provider.",
            )