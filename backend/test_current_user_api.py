
"""
API tests for the GWANI POINT current-user endpoint.

"""

import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django

django.setup()

from django.contrib.auth import get_user_model
from rest_framework.test import APIClient


User = get_user_model()


def create_test_client():
    """Create an API client with CSRF checks enabled."""

    return APIClient(
        enforce_csrf_checks=True,
        HTTP_HOST="localhost",
    )


def create_authenticated_client(user):
    """
    Create a client authenticated through the application's
    JWT cookie authentication.
    """

    from accounts.services.token_service import issue_refresh_session
    from accounts.tokens import create_access_token

    client = create_test_client()

    access_token = create_access_token(user)

    client.cookies["gwani_access"] = access_token

    return client


def create_test_user():
    """Create or retrieve a dedicated test user."""

    email = "current-user-test@gwanipoint.test"

    user, created = User.objects.get_or_create(
        email=email,
        defaults={
            "first_name": "Current",
            "last_name": "User",
            "role": "CUSTOMER",
            "is_active": True,
        },
    )

    if not user.is_active:
        user.is_active = True
        user.save(update_fields=["is_active"])

    return user


def test_authenticated_user_profile(user):
    """An authenticated user should receive their profile."""

    client = create_authenticated_client(user)

    response = client.get("/api/auth/me/")

    assert response.status_code == 200, (
        f"Expected 200, received {response.status_code}."
    )

    data = response.json()

    assert "user" in data

    profile = data["user"]

    assert profile["id"] == user.pk
    assert profile["email"] == user.email
    assert profile["first_name"] == user.first_name
    assert profile["last_name"] == user.last_name
    assert profile["role"] == user.role
    assert profile["phone_number"] == user.phone_number
    assert profile["phone_verified"] == user.phone_verified

    print("Authenticated user profile: passed")


def test_unauthenticated_user_rejected():
    """Requests without an access token should be rejected."""

    client = create_test_client()

    response = client.get("/api/auth/me/")

    assert response.status_code == 401, (
        f"Expected 401, received {response.status_code}."
    )

    print("Unauthenticated user rejection: passed")


def test_inactive_user_rejected(user):
    """Inactive users must not access their profile."""

    original_status = user.is_active

    try:
        user.is_active = False
        user.save(update_fields=["is_active"])

        client = create_authenticated_client(user)

        response = client.get("/api/auth/me/")

        assert response.status_code == 401, (
            f"Expected 401, received {response.status_code}."
        )

        print("Inactive user rejection: passed")

    finally:
        user.is_active = original_status
        user.save(update_fields=["is_active"])


def test_sensitive_information_not_exposed(user):
    """The profile response must not expose sensitive account data."""

    client = create_authenticated_client(user)

    response = client.get("/api/auth/me/")

    assert response.status_code == 200

    profile = response.json()["user"]

    forbidden_fields = {
        "password",
        "last_login",
        "is_superuser",
        "is_staff",
        "groups",
        "user_permissions",
    }

    exposed_fields = forbidden_fields.intersection(profile.keys())

    assert not exposed_fields, (
        f"Sensitive fields exposed: {exposed_fields}"
    )

    print("Sensitive information protection: passed")


def test_authenticated_get_does_not_require_csrf(user):
    """
    GET requests are safe methods and should not require a CSRF token.

    CSRF protection is required for state-changing requests such as
    POST, PUT, PATCH, and DELETE.
    """

    client = create_authenticated_client(user)

    response = client.get("/api/auth/me/")

    assert response.status_code == 200, (
        "Authenticated GET should not require a CSRF token. "
        f"Received {response.status_code}."
    )

    print("Safe GET request without CSRF token: passed")


def run_current_user_api_tests():
    """Run all current-user endpoint tests."""

    print("\nRunning GWANI POINT current-user API tests...\n")

    user = create_test_user()

    test_authenticated_user_profile(user)
    test_unauthenticated_user_rejected()
    test_inactive_user_rejected(user)
    test_sensitive_information_not_exposed(user)
    test_authenticated_get_does_not_require_csrf(user)

    print("\nAll current-user API tests passed successfully.")


if __name__ == "__main__":
    run_current_user_api_tests()
