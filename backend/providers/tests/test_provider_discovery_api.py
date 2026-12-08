
"""
API tests for GWANI POINT public provider discovery.
"""

from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from catalog.models import Service, ServiceCategory
from providers.models import ProviderProfile, ProviderService


class ProviderDiscoveryAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.customer = User.objects.create_user(
            email="customer@example.com",
            password="TestPassword123!",
            role=User.Role.CUSTOMER,
        )

        cls.approved_provider = User.objects.create_user(
            email="approved@example.com",
            password="TestPassword123!",
            role=User.Role.PROVIDER,
        )

        cls.approved_profile = ProviderProfile.objects.create(
            user=cls.approved_provider,
            business_name="Approved Plumbing Services",
            bio="Professional plumbing services.",
            city="Port Harcourt",
            state="Rivers State",
            country="Nigeria",
            years_of_experience=5,
            verification_status=ProviderProfile.VerificationStatus.APPROVED,
            is_available=True,
        )

        cls.pending_provider = User.objects.create_user(
            email="pending@example.com",
            password="TestPassword123!",
            role=User.Role.PROVIDER,
        )

        cls.pending_profile = ProviderProfile.objects.create(
            user=cls.pending_provider,
            business_name="Pending Plumbing Services",
            city="Port Harcourt",
            state="Rivers State",
            verification_status=ProviderProfile.VerificationStatus.PENDING,
            is_available=True,
        )

        cls.unavailable_provider = User.objects.create_user(
            email="unavailable@example.com",
            password="TestPassword123!",
            role=User.Role.PROVIDER,
        )

        cls.unavailable_profile = ProviderProfile.objects.create(
            user=cls.unavailable_provider,
            business_name="Unavailable Plumbing Services",
            city="Port Harcourt",
            state="Rivers State",
            verification_status=ProviderProfile.VerificationStatus.APPROVED,
            is_available=False,
        )

        cls.category = ServiceCategory.objects.create(
            name="Plumbing",
            slug="plumbing",
            description="Plumbing services.",
            is_active=True,
        )

        cls.service = Service.objects.create(
            category=cls.category,
            name="Pipe Leak Repair",
            slug="pipe-leak-repair",
            description="Repair leaking pipes.",
            is_active=True,
        )

        cls.inactive_service = Service.objects.create(
            category=cls.category,
            name="Inactive Plumbing Service",
            slug="inactive-plumbing-service",
            description="An inactive catalogue service.",
            is_active=False,
        )

        cls.approved_listing = ProviderService.objects.create(
            provider=cls.approved_profile,
            service=cls.service,
            pricing_type=ProviderService.PricingType.FIXED,
            fixed_price_kobo=1500000,
            description="Professional pipe leak repair.",
            is_active=True,
        )

        cls.pending_listing = ProviderService.objects.create(
            provider=cls.pending_profile,
            service=cls.service,
            pricing_type=ProviderService.PricingType.FIXED,
            fixed_price_kobo=1200000,
            description="Pending provider listing.",
            is_active=True,
        )

        cls.unavailable_listing = ProviderService.objects.create(
            provider=cls.unavailable_profile,
            service=cls.service,
            pricing_type=ProviderService.PricingType.FIXED,
            fixed_price_kobo=1000000,
            description="Unavailable provider listing.",
            is_active=True,
        )

        cls.inactive_catalog_listing = ProviderService.objects.create(
            provider=cls.approved_profile,
            service=cls.inactive_service,
            pricing_type=ProviderService.PricingType.FIXED,
            fixed_price_kobo=500000,
            description="Listing for an inactive catalogue service.",
            is_active=True,
        )


    def setUp(self):
        self.client.force_authenticate(user=self.customer)

    def test_provider_list_is_public(self):
        self.client.force_authenticate(user=None)

        response = self.client.get("/api/providers/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_provider_list_only_returns_approved_providers(self):
        response = self.client.get("/api/providers/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        provider_ids = [
            item["id"] for item in response.data["results"]
        ]

        self.assertIn(self.approved_profile.id, provider_ids)
        self.assertNotIn(self.pending_profile.id, provider_ids)

    def test_provider_list_excludes_unavailable_providers_by_default(self):
        response = self.client.get("/api/providers/")

        provider_ids = [
            item["id"] for item in response.data["results"]
        ]

        self.assertIn(self.approved_profile.id, provider_ids)
        self.assertNotIn(self.unavailable_profile.id, provider_ids)

    def test_provider_list_can_filter_by_city(self):
        response = self.client.get(
            "/api/providers/",
            {"city": "Port Harcourt"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        for item in response.data["results"]:
            self.assertEqual(item["city"], "Port Harcourt")

    def test_provider_list_can_filter_by_state(self):
        response = self.client.get(
            "/api/providers/",
            {"state": "Rivers State"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        for item in response.data["results"]:
            self.assertEqual(item["state"], "Rivers State")

    def test_provider_list_can_filter_by_service_slug(self):
        response = self.client.get(
            "/api/providers/",
            {"service": "pipe-leak-repair"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        provider_ids = [
            item["id"] for item in response.data["results"]
        ]

        self.assertIn(self.approved_profile.id, provider_ids)

    def test_provider_list_can_filter_by_category_slug(self):
        response = self.client.get(
            "/api/providers/",
            {"category": "plumbing"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        provider_ids = [
            item["id"] for item in response.data["results"]
        ]

        self.assertIn(self.approved_profile.id, provider_ids)

    def test_provider_list_can_filter_by_availability(self):
        response = self.client.get(
            "/api/providers/",
            {"available": "false"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        provider_ids = [
            item["id"] for item in response.data["results"]
        ]

        self.assertIn(self.unavailable_profile.id, provider_ids)
        self.assertNotIn(self.approved_profile.id, provider_ids)

    def test_provider_detail_returns_public_profile(self):
        response = self.client.get(
            f"/api/providers/{self.approved_profile.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data["business_name"],
            "Approved Plumbing Services",
        )
        self.assertTrue(response.data["is_verified"])
        self.assertIn("services", response.data)

    def test_provider_detail_does_not_expose_private_account_fields(self):
        response = self.client.get(
            f"/api/providers/{self.approved_profile.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertNotIn("user", response.data)
        self.assertNotIn("email", response.data)
        self.assertNotIn("verification_status", response.data)

    def test_provider_detail_only_shows_active_service_listings(self):
        response = self.client.get(
            f"/api/providers/{self.approved_profile.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        service_ids = [
            item["service"]["id"]
            for item in response.data["services"]
        ]

        self.assertIn(self.service.id, service_ids)
        self.assertNotIn(self.inactive_service.id, service_ids)

    def test_pending_provider_is_not_publicly_accessible(self):
        response = self.client.get(
            f"/api/providers/{self.pending_profile.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_provider_services_endpoint_returns_active_listings(self):
        response = self.client.get(
            f"/api/providers/{self.approved_profile.id}/services/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        service_ids = [
            item["service"]["id"]
            for item in response.data["results"]
        ]

        self.assertIn(self.service.id, service_ids)
        self.assertNotIn(self.inactive_service.id, service_ids)

    def test_provider_services_endpoint_is_public(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(
            f"/api/providers/{self.approved_profile.id}/services/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_unknown_provider_returns_404(self):
        response = self.client.get("/api/providers/999999/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_unknown_provider_services_returns_404(self):
        response = self.client.get("/api/providers/999999/services/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
