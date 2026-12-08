
"""
Tests for GWANI POINT customer and provider registration.
"""

from unittest.mock import patch

from django.db import IntegrityError
from django.test import TestCase

from rest_framework.test import APIClient

from accounts.models import User
from accounts.serializers import RegistrationSerializer
from providers.models import ProviderProfile


class RegistrationSerializerTests(TestCase):
    """Test customer and provider account creation."""

    def get_registration_data(self, **overrides):
        data = {
            "email": "provider@example.com",
            "first_name": "Test",
            "last_name": "Provider",
            "phone_number": "08012345678",
            "role": User.Role.PROVIDER,
            "password": "SecureTestPassword!2026",
            "password_confirm": "SecureTestPassword!2026",
        }

        data.update(overrides)
        return data

    def test_customer_registration_does_not_create_provider_profile(self):
        data = self.get_registration_data(
            email="customer@example.com",
            role=User.Role.CUSTOMER,
        )

        serializer = RegistrationSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)

        user = serializer.save()

        self.assertEqual(user.role, User.Role.CUSTOMER)
        self.assertFalse(
            ProviderProfile.objects.filter(user=user).exists()
        )

    def test_provider_registration_creates_provider_profile(self):
        data = self.get_registration_data()

        serializer = RegistrationSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)

        user = serializer.save()

        self.assertEqual(user.role, User.Role.PROVIDER)

        profile = ProviderProfile.objects.get(user=user)

        self.assertEqual(
            profile.verification_status,
            ProviderProfile.VerificationStatus.PENDING,
        )
        self.assertEqual(profile.city, "Port Harcourt")
        self.assertEqual(profile.state, "Rivers State")
        self.assertEqual(profile.country, "Nigeria")
        self.assertEqual(profile.years_of_experience, 0)
        self.assertTrue(profile.is_available)

    def test_registration_defaults_to_customer_role(self):
        data = self.get_registration_data(
            email="default@example.com",
        )
        data.pop("role")

        serializer = RegistrationSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)

        user = serializer.save()

        self.assertEqual(user.role, User.Role.CUSTOMER)
        self.assertFalse(
            ProviderProfile.objects.filter(user=user).exists()
        )

    def test_provider_profile_creation_failure_rolls_back_user(self):
        data = self.get_registration_data(
            email="rollback@example.com",
        )

        serializer = RegistrationSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)

        with patch(
            "accounts.serializers.ProviderProfile.objects.create",
            side_effect=IntegrityError("Simulated profile creation failure"),
        ):
            with self.assertRaises(IntegrityError):
                serializer.save()

        self.assertFalse(
            User.objects.filter(email="rollback@example.com").exists()
        )


class RegistrationAPITests(TestCase):
    """Test registration through the HTTP API."""

    def setUp(self):
        self.client = APIClient()
        self.url = "/api/auth/register/"

    def test_provider_registration_creates_profile(self):
        data = {
            "email": "api-provider@example.com",
            "first_name": "API",
            "last_name": "Provider",
            "phone_number": "08098765432",
            "role": User.Role.PROVIDER,
            "password": "SecureTestPassword!2026",
            "password_confirm": "SecureTestPassword!2026",
        }

        response = self.client.post(
            self.url,
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        user = User.objects.get(
            email="api-provider@example.com"
        )

        self.assertTrue(
            ProviderProfile.objects.filter(user=user).exists()
        )

    def test_customer_registration_does_not_create_profile(self):
        data = {
            "email": "api-customer@example.com",
            "first_name": "API",
            "last_name": "Customer",
            "phone_number": "08087654321",
            "role": User.Role.CUSTOMER,
            "password": "SecureTestPassword!2026",
            "password_confirm": "SecureTestPassword!2026",
        }

        response = self.client.post(
            self.url,
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        user = User.objects.get(
            email="api-customer@example.com"
        )

        self.assertFalse(
            ProviderProfile.objects.filter(user=user).exists()
        )
