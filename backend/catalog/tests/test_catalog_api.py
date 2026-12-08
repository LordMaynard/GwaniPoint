
"""
Automated API tests for the GWANI POINT service catalogue.
"""

from rest_framework import status
from rest_framework.test import APITestCase

from catalog.models import Service, ServiceCategory


class ServiceCatalogueAPITests(APITestCase):
    """Test public catalogue API endpoints."""

    @classmethod
    def setUpTestData(cls):
        """Create test categories and services."""

        cls.plumbing = ServiceCategory.objects.create(
            name="Plumbing",
            slug="plumbing",
            description="Plumbing services.",
            is_active=True,
            display_order=1,
        )

        cls.electrical = ServiceCategory.objects.create(
            name="Electrical Services",
            slug="electrical-services",
            description="Electrical services.",
            is_active=True,
            display_order=2,
        )

        cls.inactive_category = ServiceCategory.objects.create(
            name="Inactive Category",
            slug="inactive-category",
            description="This category is unavailable.",
            is_active=False,
            display_order=3,
        )

        cls.pipe_installation = Service.objects.create(
            category=cls.plumbing,
            name="Pipe Installation",
            slug="pipe-installation",
            description="Installation of water pipes.",
            is_active=True,
            is_featured=True,
            display_order=1,
        )

        cls.pipe_repair = Service.objects.create(
            category=cls.plumbing,
            name="Pipe Leak Repair",
            slug="pipe-leak-repair",
            description="Repairing leaking water pipes.",
            is_active=True,
            is_featured=False,
            display_order=2,
        )

        cls.house_wiring = Service.objects.create(
            category=cls.electrical,
            name="House Wiring",
            slug="house-wiring",
            description="Electrical wiring for buildings.",
            is_active=True,
            is_featured=True,
            display_order=1,
        )

        cls.inactive_service = Service.objects.create(
            category=cls.plumbing,
            name="Inactive Plumbing Service",
            slug="inactive-plumbing-service",
            description="This service is unavailable.",
            is_active=False,
        )

        cls.service_in_inactive_category = Service.objects.create(
            category=cls.inactive_category,
            name="Hidden Service",
            slug="hidden-service",
            description="This belongs to an inactive category.",
            is_active=True,
        )

    def test_categories_are_public(self):
        """Unauthenticated visitors can retrieve active categories."""

        response = self.client.get("/api/catalog/categories/")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(len(response.data), 2)

        returned_slugs = {
            category["slug"]
            for category in response.data
        }

        self.assertEqual(
            returned_slugs,
            {"plumbing", "electrical-services"},
        )

    def test_category_detail_includes_active_services(self):
        """Category details include only active services."""

        response = self.client.get(
            "/api/catalog/categories/plumbing/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["name"],
            "Plumbing",
        )

        self.assertEqual(
            response.data["service_count"],
            2,
        )

        returned_slugs = {
            service["slug"]
            for service in response.data["services"]
        }

        self.assertEqual(
            returned_slugs,
            {
                "pipe-installation",
                "pipe-leak-repair",
            },
        )

    def test_inactive_category_detail_returns_404(self):
        """Inactive categories cannot be retrieved publicly."""

        response = self.client.get(
            "/api/catalog/categories/inactive-category/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_services_are_public(self):
        """Unauthenticated visitors can retrieve active services."""

        response = self.client.get("/api/catalog/services/")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(len(response.data), 3)

        returned_slugs = {
            service["slug"]
            for service in response.data
        }

        self.assertEqual(
            returned_slugs,
            {
                "pipe-installation",
                "pipe-leak-repair",
                "house-wiring",
            },
        )

    def test_services_can_be_filtered_by_category(self):
        """Visitors can filter services using a category slug."""

        response = self.client.get(
            "/api/catalog/services/?category=plumbing"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        returned_slugs = {
            service["slug"]
            for service in response.data
        }

        self.assertEqual(
            returned_slugs,
            {
                "pipe-installation",
                "pipe-leak-repair",
            },
        )

    def test_services_can_be_searched(self):
        """Visitors can search service names and descriptions."""

        response = self.client.get(
            "/api/catalog/services/?search=leaking"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        returned_slugs = {
            service["slug"]
            for service in response.data
        }

        self.assertEqual(
            returned_slugs,
            {"pipe-leak-repair"},
        )

    def test_featured_services_filter(self):
        """Visitors can retrieve only featured services."""

        response = self.client.get(
            "/api/catalog/services/?featured=true"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        returned_slugs = {
            service["slug"]
            for service in response.data
        }

        self.assertEqual(
            returned_slugs,
            {
                "pipe-installation",
                "house-wiring",
            },
        )

    def test_non_featured_services_filter(self):
        """Visitors can retrieve only non-featured services."""

        response = self.client.get(
            "/api/catalog/services/?featured=false"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        returned_slugs = {
            service["slug"]
            for service in response.data
        }

        self.assertEqual(
            returned_slugs,
            {"pipe-leak-repair"},
        )

    def test_service_detail(self):
        """Visitors can retrieve an individual active service."""

        response = self.client.get(
            "/api/catalog/services/pipe-installation/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["name"],
            "Pipe Installation",
        )

        self.assertEqual(
            response.data["category_slug"],
            "plumbing",
        )

    def test_inactive_service_returns_404(self):
        """Inactive services cannot be retrieved publicly."""

        response = self.client.get(
            "/api/catalog/services/inactive-plumbing-service/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_service_in_inactive_category_returns_404(self):
        """Active services under inactive categories stay hidden."""

        response = self.client.get(
            "/api/catalog/services/hidden-service/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_unknown_service_returns_404(self):
        """Unknown service slugs return a 404 response."""

        response = self.client.get(
            "/api/catalog/services/nonexistent-service/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_unknown_category_returns_404(self):
        """Unknown category slugs return a 404 response."""

        response = self.client.get(
            "/api/catalog/categories/nonexistent-category/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )
