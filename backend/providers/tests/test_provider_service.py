
"""
Automated tests for GWANI POINT provider service management.
"""

from django.contrib.auth import get_user_model
from django.test import TestCase

from catalog.models import Service, ServiceCategory

from providers.models import (
    ProviderProfile,
    ProviderService,
)

from providers.services.provider_service import (
    ProviderNotEligibleError,
    ProviderListingError,
    create_provider_service,
    update_provider_service,
    deactivate_provider_service,
    reactivate_provider_service,
)


User = get_user_model()


class ProviderServiceTests(TestCase):
    """Tests for provider service listing business logic."""

    def setUp(self):
        """Create reusable users, profiles, and catalogue services."""

        self.provider_user = User.objects.create_user(
            email="provider@example.com",
            password="StrongTestPassword123!",
            role=User.Role.PROVIDER,
        )

        self.customer_user = User.objects.create_user(
            email="customer@example.com",
            password="StrongTestPassword123!",
            role=User.Role.CUSTOMER,
        )

        self.provider_profile = ProviderProfile.objects.create(
            user=self.provider_user,
            business_name="Test Plumbing Services",
            verification_status=(
                ProviderProfile.VerificationStatus.APPROVED
            ),
        )

        self.category = ServiceCategory.objects.create(
            name="Plumbing",
            slug="plumbing",
            description="Plumbing services.",
        )

        self.service = Service.objects.create(
            category=self.category,
            name="Pipe Leak Repair",
            slug="pipe-leak-repair",
            description="Repair leaking pipes.",
        )

    def create_fixed_listing(self):
        """Create a valid fixed-price listing for testing."""

        return create_provider_service(
            user=self.provider_user,
            service_id=self.service.id,
            pricing_type=ProviderService.PricingType.FIXED,
            fixed_price_kobo=1_500_000,
            description="Professional pipe leak repair.",
        )

    def test_approved_provider_can_create_fixed_listing(self):
        listing = self.create_fixed_listing()

        self.assertEqual(listing.provider, self.provider_profile)
        self.assertEqual(listing.service, self.service)
        self.assertEqual(
            listing.pricing_type,
            ProviderService.PricingType.FIXED,
        )
        self.assertEqual(listing.fixed_price_kobo, 1_500_000)
        self.assertTrue(listing.is_active)

    def test_approved_provider_can_create_quotation_listing(self):
        listing = create_provider_service(
            user=self.provider_user,
            service_id=self.service.id,
            pricing_type=ProviderService.PricingType.QUOTE,
            description="Contact us for a quotation.",
        )

        self.assertEqual(
            listing.pricing_type,
            ProviderService.PricingType.QUOTE,
        )
        self.assertIsNone(listing.fixed_price_kobo)

    def test_customer_cannot_create_provider_listing(self):
        with self.assertRaises(ProviderNotEligibleError):
            create_provider_service(
                user=self.customer_user,
                service_id=self.service.id,
                pricing_type=ProviderService.PricingType.QUOTE,
            )

    def test_pending_provider_cannot_create_listing(self):
        self.provider_profile.verification_status = (
            ProviderProfile.VerificationStatus.PENDING
        )
        self.provider_profile.save()

        with self.assertRaises(ProviderNotEligibleError):
            self.create_fixed_listing()

    def test_rejected_provider_cannot_create_listing(self):
        self.provider_profile.verification_status = (
            ProviderProfile.VerificationStatus.REJECTED
        )
        self.provider_profile.save()

        with self.assertRaises(ProviderNotEligibleError):
            self.create_fixed_listing()

    def test_suspended_provider_cannot_create_listing(self):
        self.provider_profile.verification_status = (
            ProviderProfile.VerificationStatus.SUSPENDED
        )
        self.provider_profile.save()

        with self.assertRaises(ProviderNotEligibleError):
            self.create_fixed_listing()

    def test_provider_without_profile_cannot_create_listing(self):
        another_provider = User.objects.create_user(
            email="another@example.com",
            password="StrongTestPassword123!",
            role=User.Role.PROVIDER,
        )

        with self.assertRaises(ProviderNotEligibleError):
            create_provider_service(
                user=another_provider,
                service_id=self.service.id,
                pricing_type=ProviderService.PricingType.QUOTE,
            )

    def test_fixed_listing_requires_valid_price(self):
        with self.assertRaises(ProviderListingError):
            create_provider_service(
                user=self.provider_user,
                service_id=self.service.id,
                pricing_type=ProviderService.PricingType.FIXED,
            )

    def test_boolean_is_not_accepted_as_price(self):
        with self.assertRaises(ProviderListingError):
            create_provider_service(
                user=self.provider_user,
                service_id=self.service.id,
                pricing_type=ProviderService.PricingType.FIXED,
                fixed_price_kobo=True,
            )

    def test_quotation_listing_rejects_fixed_price(self):
        with self.assertRaises(ProviderListingError):
            create_provider_service(
                user=self.provider_user,
                service_id=self.service.id,
                pricing_type=ProviderService.PricingType.QUOTE,
                fixed_price_kobo=1_500_000,
            )

    def test_duplicate_provider_listing_is_rejected(self):
        self.create_fixed_listing()

        with self.assertRaises(ProviderListingError):
            self.create_fixed_listing()

    def test_inactive_catalogue_service_cannot_be_listed(self):
        self.service.is_active = False
        self.service.save()

        with self.assertRaises(ProviderListingError):
            create_provider_service(
                user=self.provider_user,
                service_id=self.service.id,
                pricing_type=ProviderService.PricingType.QUOTE,
            )

    def test_provider_can_update_own_listing(self):
        listing = self.create_fixed_listing()

        updated_listing = update_provider_service(
            user=self.provider_user,
            listing_id=listing.id,
            fixed_price_kobo=2_000_000,
            description="Updated professional repair service.",
        )

        self.assertEqual(updated_listing.fixed_price_kobo, 2_000_000)
        self.assertEqual(
            updated_listing.description,
            "Updated professional repair service.",
        )

    def test_provider_can_change_fixed_pricing_to_quotation(self):
        listing = self.create_fixed_listing()

        updated_listing = update_provider_service(
            user=self.provider_user,
            listing_id=listing.id,
            pricing_type=ProviderService.PricingType.QUOTE,
        )

        self.assertEqual(
            updated_listing.pricing_type,
            ProviderService.PricingType.QUOTE,
        )
        self.assertIsNone(updated_listing.fixed_price_kobo)

    def test_provider_cannot_change_quotation_to_fixed_without_price(self):
        listing = create_provider_service(
            user=self.provider_user,
            service_id=self.service.id,
            pricing_type=ProviderService.PricingType.QUOTE,
        )

        with self.assertRaises(ProviderListingError):
            update_provider_service(
                user=self.provider_user,
                listing_id=listing.id,
                pricing_type=ProviderService.PricingType.FIXED,
            )

    def test_provider_can_change_quotation_to_fixed_with_price(self):
        listing = create_provider_service(
            user=self.provider_user,
            service_id=self.service.id,
            pricing_type=ProviderService.PricingType.QUOTE,
        )

        updated_listing = update_provider_service(
            user=self.provider_user,
            listing_id=listing.id,
            pricing_type=ProviderService.PricingType.FIXED,
            fixed_price_kobo=1_800_000,
        )

        self.assertEqual(
            updated_listing.pricing_type,
            ProviderService.PricingType.FIXED,
        )
        self.assertEqual(updated_listing.fixed_price_kobo, 1_800_000)

    def test_provider_cannot_update_another_providers_listing(self):
        listing = self.create_fixed_listing()

        another_user = User.objects.create_user(
            email="another-provider@example.com",
            password="StrongTestPassword123!",
            role=User.Role.PROVIDER,
        )

        ProviderProfile.objects.create(
            user=another_user,
            business_name="Another Plumbing Business",
            verification_status=(
                ProviderProfile.VerificationStatus.APPROVED
            ),
        )

        with self.assertRaises(ProviderListingError):
            update_provider_service(
                user=another_user,
                listing_id=listing.id,
                description="Unauthorized update.",
            )

    def test_provider_can_deactivate_own_listing(self):
        listing = self.create_fixed_listing()

        deactivated = deactivate_provider_service(
            user=self.provider_user,
            listing_id=listing.id,
        )

        self.assertFalse(deactivated.is_active)

    def test_provider_can_reactivate_own_listing(self):
        listing = self.create_fixed_listing()

        deactivate_provider_service(
            user=self.provider_user,
            listing_id=listing.id,
        )

        reactivated = reactivate_provider_service(
            user=self.provider_user,
            listing_id=listing.id,
        )

        self.assertTrue(reactivated.is_active)

    def test_suspended_provider_cannot_reactivate_listing(self):
        listing = self.create_fixed_listing()

        deactivate_provider_service(
            user=self.provider_user,
            listing_id=listing.id,
        )

        self.provider_profile.verification_status = (
            ProviderProfile.VerificationStatus.SUSPENDED
        )
        self.provider_profile.save()

        with self.assertRaises(ProviderNotEligibleError):
            reactivate_provider_service(
                user=self.provider_user,
                listing_id=listing.id,
            )

    def test_provider_cannot_deactivate_another_providers_listing(self):
        listing = self.create_fixed_listing()

        another_user = User.objects.create_user(
            email="other-provider@example.com",
            password="StrongTestPassword123!",
            role=User.Role.PROVIDER,
        )

        ProviderProfile.objects.create(
            user=another_user,
            business_name="Other Provider",
            verification_status=(
                ProviderProfile.VerificationStatus.APPROVED
            ),
        )

        with self.assertRaises(ProviderListingError):
            deactivate_provider_service(
                user=another_user,
                listing_id=listing.id,
            )
