
"""
Automated API tests for GWANI POINT provider management.

Covers:
- Provider profile retrieval and updates.
- Provider service listing creation and retrieval.
- Provider service listing updates and deactivation.
- Provider service listing reactivation.
- Authentication and authorization.
- Provider approval requirements.
- Listing ownership and request validation.
"""

from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase, APIClient

from catalog.models import Service, ServiceCategory
from providers.models import ProviderProfile, ProviderService


User = get_user_model()


class ProviderAPITests(APITestCase):
    """Tests for the provider management HTTP API."""

    def setUp(self):
        self.client = APIClient()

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

        self.other_provider_user = User.objects.create_user(
            email="other-provider@example.com",
            password="StrongTestPassword123!",
            role=User.Role.PROVIDER,
        )

        self.provider_profile = ProviderProfile.objects.create(
            user=self.provider_user,
            business_name="Test Plumbing Services",
            bio="Professional plumbing services.",
            business_address="12 Ada George Road",
            city="Port Harcourt",
            state="Rivers State",
            country="Nigeria",
            years_of_experience=5,
            verification_status=(
                ProviderProfile.VerificationStatus.APPROVED
            ),
        )

        self.other_provider_profile = ProviderProfile.objects.create(
            user=self.other_provider_user,
            business_name="Other Plumbing Services",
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

        self.profile_url = reverse(
            "providers:my-profile"
        )

        self.services_url = reverse(
            "providers:my-services"
        )

        self.client.force_authenticate(
            user=self.provider_user
        )

    def create_listing(self):
        """Create a listing through the actual provider API."""

        response = self.client.post(
            self.services_url,
            {
                "service_id": self.service.id,
                "pricing_type": ProviderService.PricingType.FIXED,
                "fixed_price_kobo": 1_500_000,
                "description": "Professional pipe leak repair.",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        return response.data

    # ---------------------------------------------------------
    # Provider profile API tests
    # ---------------------------------------------------------

    def test_provider_can_retrieve_own_profile(self):
        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["business_name"],
            "Test Plumbing Services",
        )

        self.assertEqual(
            response.data["user"],
            self.provider_user.id,
        )

        self.assertTrue(response.data["is_verified"])

    def test_provider_can_update_own_profile(self):
        response = self.client.patch(
            self.profile_url,
            {
                "business_name": "Updated Plumbing Services",
                "bio": "Updated professional plumbing services.",
                "years_of_experience": 8,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.provider_profile.refresh_from_db()

        self.assertEqual(
            self.provider_profile.business_name,
            "Updated Plumbing Services",
        )

        self.assertEqual(
            self.provider_profile.years_of_experience,
            8,
        )

    def test_provider_cannot_change_verification_status(self):
        response = self.client.patch(
            self.profile_url,
            {
                "verification_status": (
                    ProviderProfile.VerificationStatus.SUSPENDED
                ),
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.provider_profile.refresh_from_db()

        self.assertEqual(
            self.provider_profile.verification_status,
            ProviderProfile.VerificationStatus.APPROVED,
        )

    def test_customer_cannot_access_provider_profile(self):
        self.client.force_authenticate(
            user=self.customer_user
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_provider_without_profile_receives_not_found(self):
        user_without_profile = User.objects.create_user(
            email="no-profile@example.com",
            password="StrongTestPassword123!",
            role=User.Role.PROVIDER,
        )

        self.client.force_authenticate(
            user=user_without_profile
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_unauthenticated_user_cannot_access_profile(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(self.profile_url)

        self.assertIn(
            response.status_code,
            [
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_403_FORBIDDEN,
            ],
        )

    # ---------------------------------------------------------
    # Provider service listing API tests
    # ---------------------------------------------------------

    def test_approved_provider_can_list_own_services(self):
        self.create_listing()

        response = self.client.get(self.services_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(len(response.data), 1)

        self.assertEqual(
            response.data[0]["service"]["id"],
            self.service.id,
        )

    def test_provider_can_create_fixed_price_listing(self):
        response = self.client.post(
            self.services_url,
            {
                "service_id": self.service.id,
                "pricing_type": ProviderService.PricingType.FIXED,
                "fixed_price_kobo": 2_000_000,
                "description": "Fixed-price plumbing service.",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertEqual(
            response.data["fixed_price_kobo"],
            2_000_000,
        )

        self.assertEqual(
            ProviderService.objects.count(),
            1,
        )

    def test_provider_can_create_quotation_listing(self):
        response = self.client.post(
            self.services_url,
            {
                "service_id": self.service.id,
                "pricing_type": ProviderService.PricingType.QUOTE,
                "description": "Contact us for a quotation.",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertEqual(
            response.data["pricing_type"],
            ProviderService.PricingType.QUOTE,
        )

        self.assertIsNone(
            response.data["fixed_price_kobo"]
        )

    def test_customer_cannot_create_provider_listing(self):
        self.client.force_authenticate(
            user=self.customer_user
        )

        response = self.client.post(
            self.services_url,
            {
                "service_id": self.service.id,
                "pricing_type": ProviderService.PricingType.QUOTE,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertEqual(
            ProviderService.objects.count(),
            0,
        )

    def test_pending_provider_can_list_but_cannot_create_services(self):
        self.provider_profile.verification_status = (
            ProviderProfile.VerificationStatus.PENDING
        )
        self.provider_profile.save()

        list_response = self.client.get(
            self.services_url
        )

        self.assertEqual(
            list_response.status_code,
            status.HTTP_200_OK,
        )

        create_response = self.client.post(
            self.services_url,
            {
                "service_id": self.service.id,
                "pricing_type": ProviderService.PricingType.QUOTE,
            },
            format="json",
        )

        self.assertEqual(
            create_response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_fixed_price_listing_requires_a_price(self):
        response = self.client.post(
            self.services_url,
            {
                "service_id": self.service.id,
                "pricing_type": ProviderService.PricingType.FIXED,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_quotation_listing_rejects_fixed_price(self):
        response = self.client.post(
            self.services_url,
            {
                "service_id": self.service.id,
                "pricing_type": ProviderService.PricingType.QUOTE,
                "fixed_price_kobo": 1_500_000,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_inactive_catalogue_service_cannot_be_selected(self):
        self.service.is_active = False
        self.service.save()

        response = self.client.post(
            self.services_url,
            {
                "service_id": self.service.id,
                "pricing_type": ProviderService.PricingType.QUOTE,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_duplicate_service_listing_is_rejected(self):
        self.create_listing()

        response = self.client.post(
            self.services_url,
            {
                "service_id": self.service.id,
                "pricing_type": ProviderService.PricingType.QUOTE,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    # ---------------------------------------------------------
    # Individual provider service API tests
    # ---------------------------------------------------------

    def test_provider_can_retrieve_own_listing(self):
        listing = self.create_listing()

        detail_url = reverse(
            "providers:my-service-detail",
            kwargs={"listing_id": listing["id"]},
        )

        response = self.client.get(detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["id"],
            listing["id"],
        )

    def test_provider_can_update_own_listing(self):
        listing = self.create_listing()

        detail_url = reverse(
            "providers:my-service-detail",
            kwargs={"listing_id": listing["id"]},
        )

        response = self.client.patch(
            detail_url,
            {
                "description": "Updated plumbing service description.",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        provider_listing = ProviderService.objects.get(
            pk=listing["id"]
        )

        self.assertEqual(
            provider_listing.description,
            "Updated plumbing service description.",
        )

    def test_provider_can_deactivate_own_listing(self):
        listing = self.create_listing()

        detail_url = reverse(
            "providers:my-service-detail",
            kwargs={"listing_id": listing["id"]},
        )

        response = self.client.delete(detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        provider_listing = ProviderService.objects.get(
            pk=listing["id"]
        )

        self.assertFalse(provider_listing.is_active)

    def test_provider_can_reactivate_own_listing(self):
        listing = self.create_listing()

        detail_url = reverse(
            "providers:my-service-detail",
            kwargs={"listing_id": listing["id"]},
        )

        self.client.delete(detail_url)

        reactivate_url = reverse(
            "providers:reactivate-service",
            kwargs={"listing_id": listing["id"]},
        )

        response = self.client.post(
            reactivate_url,
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        provider_listing = ProviderService.objects.get(
            pk=listing["id"]
        )

        self.assertTrue(provider_listing.is_active)

    def test_provider_cannot_retrieve_another_providers_listing(self):
        listing = self.create_listing()

        detail_url = reverse(
            "providers:my-service-detail",
            kwargs={"listing_id": listing["id"]},
        )

        self.client.force_authenticate(
            user=self.other_provider_user
        )

        response = self.client.get(detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_provider_cannot_update_another_providers_listing(self):
        listing = self.create_listing()

        detail_url = reverse(
            "providers:my-service-detail",
            kwargs={"listing_id": listing["id"]},
        )

        self.client.force_authenticate(
            user=self.other_provider_user
        )

        response = self.client.patch(
            detail_url,
            {
                "description": "Unauthorized update.",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_provider_cannot_deactivate_another_providers_listing(self):
        listing = self.create_listing()

        detail_url = reverse(
            "providers:my-service-detail",
            kwargs={"listing_id": listing["id"]},
        )

        self.client.force_authenticate(
            user=self.other_provider_user
        )

        response = self.client.delete(detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        provider_listing = ProviderService.objects.get(
            pk=listing["id"]
        )

        self.assertTrue(provider_listing.is_active)

    def test_unapproved_provider_cannot_reactivate_listing(self):
        listing = self.create_listing()

        detail_url = reverse(
            "providers:my-service-detail",
            kwargs={"listing_id": listing["id"]},
        )

        self.client.delete(detail_url)

        self.provider_profile.verification_status = (
            ProviderProfile.VerificationStatus.SUSPENDED
        )
        self.provider_profile.save()

        reactivate_url = reverse(
            "providers:reactivate-service",
            kwargs={"listing_id": listing["id"]},
        )

        response = self.client.post(
            reactivate_url,
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )
