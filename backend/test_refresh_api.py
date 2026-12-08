
"""
Integration tests for the GWANI POINT refresh-token API.
"""

import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from uuid import UUID

from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from accounts.models import RefreshTokenRecord
from accounts.services.token_service import issue_refresh_session
from accounts.tokens import decode_token


User = get_user_model()

REFRESH_URL = "/api/auth/refresh/"
CSRF_URL = "/api/auth/csrf/"

TEST_EMAIL = "refresh_api_test@example.com"
TEST_PASSWORD = "TestPassword@12345"


def create_test_client():
    """Create an API client with CSRF checks enabled."""

    return APIClient(
        enforce_csrf_checks=True,
        HTTP_HOST="localhost",
    )


def obtain_csrf_token(client):
    """Obtain a fresh CSRF token for a POST request."""

    response = client.get(CSRF_URL)

    assert response.status_code == 200, (
        f"CSRF request failed: {response.status_code}"
    )

    assert "csrftoken" in client.cookies, (
        "CSRF cookie was not created."
    )

    return response.json()["csrfToken"]


def set_refresh_cookie(client, token):
    """Set the refresh token cookie on the test client."""

    cookie_name = settings.JWT_REFRESH_COOKIE_NAME

    client.cookies[cookie_name] = token
    client.cookies[cookie_name]["path"] = (
        settings.JWT_REFRESH_COOKIE_PATH
    )


def set_access_cookie(client, token="test-access-token"):
    """Set an access cookie for cookie-clearing tests."""

    cookie_name = settings.JWT_ACCESS_COOKIE_NAME

    client.cookies[cookie_name] = token
    client.cookies[cookie_name]["path"] = (
        settings.JWT_ACCESS_COOKIE_PATH
    )


def assert_cookie_deleted(cookie, cookie_name):
    """
    Verify that a cookie has been scheduled for deletion.

    Accept either max-age=0 or an expiration date in the past.
    """

    assert cookie is not None, (
        f"{cookie_name} deletion instruction is missing."
    )

    max_age = cookie["max-age"]
    expires = cookie["expires"]

    max_age_is_zero = str(max_age) == "0"

    expiration_is_past = False

    if expires:
        expiration_date = parsedate_to_datetime(expires)

        if expiration_date.tzinfo is None:
            expiration_date = expiration_date.replace(
                tzinfo=timezone.utc
            )

        expiration_is_past = (
            expiration_date <= datetime.now(timezone.utc)
        )

    assert max_age_is_zero or expiration_is_past, (
        f"{cookie_name} has not been scheduled for deletion. "
        f"max-age={max_age!r}, expires={expires!r}"
    )


def assert_authentication_cookies_cleared(response):
    """Verify that both authentication cookies are deleted."""

    access_cookie = response.cookies.get(
        settings.JWT_ACCESS_COOKIE_NAME
    )

    refresh_cookie = response.cookies.get(
        settings.JWT_REFRESH_COOKIE_NAME
    )

    assert_cookie_deleted(
        access_cookie,
        settings.JWT_ACCESS_COOKIE_NAME,
    )

    assert_cookie_deleted(
        refresh_cookie,
        settings.JWT_REFRESH_COOKIE_NAME,
    )


def test_successful_refresh(user):
    """Test successful token rotation."""

    client = create_test_client()

    old_refresh_token, old_record = issue_refresh_session(
        user=user,
        user_agent="GWANI POINT refresh API test",
    )

    set_refresh_cookie(client, old_refresh_token)

    csrf_token = obtain_csrf_token(client)

    response = client.post(
        REFRESH_URL,
        {},
        format="json",
        HTTP_X_CSRFTOKEN=csrf_token,
    )

    assert response.status_code == 200, (
        f"Refresh failed: {response.status_code} - "
        f"{response.content.decode()}"
    )

    response_data = response.json()

    assert response_data["message"] == (
        "Session refreshed successfully."
    )

    assert response_data["user"]["email"] == user.email

    new_access_cookie = response.cookies.get(
        settings.JWT_ACCESS_COOKIE_NAME
    )

    new_refresh_cookie = response.cookies.get(
        settings.JWT_REFRESH_COOKIE_NAME
    )

    assert new_access_cookie is not None, (
        "New access cookie was not issued."
    )

    assert new_refresh_cookie is not None, (
        "New refresh cookie was not issued."
    )

    assert new_access_cookie["httponly"], (
        "New access cookie is not HttpOnly."
    )

    assert new_refresh_cookie["httponly"], (
        "New refresh cookie is not HttpOnly."
    )

    assert int(new_access_cookie["max-age"]) == (
        settings.JWT_ACCESS_TOKEN_LIFETIME_SECONDS
    )

    assert int(new_refresh_cookie["max-age"]) == (
        settings.JWT_REFRESH_TOKEN_LIFETIME_SECONDS
    )

    assert new_access_cookie["path"] == (
        settings.JWT_ACCESS_COOKIE_PATH
    )

    assert new_refresh_cookie["path"] == (
        settings.JWT_REFRESH_COOKIE_PATH
    )

    print("Successful refresh: passed")
    print("New authentication cookies: passed")
    print("HttpOnly cookie protection: passed")
    print("Cookie expiry and paths: passed")

    assert "access_token" not in response_data
    assert "refresh_token" not in response_data

    print("JWT tokens excluded from response body: passed")

    new_refresh_token = new_refresh_cookie.value

    new_payload = decode_token(
        new_refresh_token,
        expected_type="refresh",
    )

    new_jti = UUID(new_payload["jti"])

    new_record = RefreshTokenRecord.objects.get(
        jti=new_jti
    )

    old_record.refresh_from_db()

    assert old_record.revoked_at is not None, (
        "Old refresh token was not revoked."
    )

    assert old_record.replaced_by_id == new_record.pk, (
        "Old refresh token was not linked to its replacement."
    )

    assert new_record.revoked_at is None, (
        "New refresh token should be active."
    )

    assert new_record.family_id == old_record.family_id, (
        "Refresh token family ID changed during rotation."
    )

    assert new_record.user_id == user.pk

    print("Old refresh token revocation: passed")
    print("New refresh session persistence: passed")
    print("Refresh token family continuity: passed")

    return old_refresh_token, old_record


def test_missing_refresh_token():
    """Test that requests without a refresh cookie are rejected."""

    client = create_test_client()

    csrf_token = obtain_csrf_token(client)

    response = client.post(
        REFRESH_URL,
        {},
        format="json",
        HTTP_X_CSRFTOKEN=csrf_token,
    )

    assert response.status_code == 401, (
        f"Expected 401, received {response.status_code}."
    )

    assert_authentication_cookies_cleared(response)

    print("Missing refresh token rejection: passed")
    print("Authentication cookies cleared: passed")


def test_invalid_refresh_token():
    """Test rejection of an invalid refresh token."""

    client = create_test_client()

    set_refresh_cookie(
        client,
        "this-is-not-a-valid-jwt",
    )

    set_access_cookie(client)

    csrf_token = obtain_csrf_token(client)

    response = client.post(
        REFRESH_URL,
        {},
        format="json",
        HTTP_X_CSRFTOKEN=csrf_token,
    )

    assert response.status_code == 401, (
        f"Expected 401, received {response.status_code}."
    )

    assert_authentication_cookies_cleared(response)

    print("Invalid refresh token rejection: passed")
    print("Invalid-token cookie clearing: passed")


def test_csrf_protection(user):
    """Test that refresh requests without CSRF validation are rejected."""

    client = create_test_client()

    refresh_token, record = issue_refresh_session(
        user=user,
        user_agent="GWANI POINT CSRF test",
    )

    set_refresh_cookie(client, refresh_token)

    # Intentionally do not obtain or send a CSRF token.
    response = client.post(
        REFRESH_URL,
        {},
        format="json",
    )

    assert response.status_code == 403, (
        f"Expected CSRF rejection with 403, "
        f"received {response.status_code}."
    )

    record.refresh_from_db()

    assert record.revoked_at is None, (
        "CSRF rejection should not consume the refresh token."
    )

    print("Refresh endpoint CSRF protection: passed")


def test_refresh_token_reuse(user, old_refresh_token, old_record):
    """
    Test that reuse of an already-rotated token is rejected
    and revokes the remaining active token family.
    """

    client = create_test_client()

    active_record = RefreshTokenRecord.objects.get(
        family_id=old_record.family_id,
        revoked_at__isnull=True,
    )

    assert active_record.pk != old_record.pk

    set_refresh_cookie(client, old_refresh_token)

    csrf_token = obtain_csrf_token(client)

    response = client.post(
        REFRESH_URL,
        {},
        format="json",
        HTTP_X_CSRFTOKEN=csrf_token,
    )

    assert response.status_code == 401, (
        f"Expected reused-token rejection with 401, "
        f"received {response.status_code}."
    )

    assert_authentication_cookies_cleared(response)

    active_record.refresh_from_db()

    assert active_record.revoked_at is not None, (
        "Active token family was not revoked after token reuse."
    )

    remaining_active_records = RefreshTokenRecord.objects.filter(
        family_id=old_record.family_id,
        revoked_at__isnull=True,
    ).count()

    assert remaining_active_records == 0, (
        "Some refresh tokens in the compromised family remain active."
    )

    print("Refresh token reuse rejection: passed")
    print("Token family revocation after reuse: passed")


def run_refresh_api_tests():
    """Run all refresh API integration tests."""

    User.objects.filter(email=TEST_EMAIL).delete()

    user = User.objects.create_user(
        email=TEST_EMAIL,
        password=TEST_PASSWORD,
        first_name="Refresh",
        last_name="Tester",
    )

    try:
        print("\nRunning GWANI POINT refresh API tests...\n")

        old_token, old_record = test_successful_refresh(user)

        test_missing_refresh_token()

        test_invalid_refresh_token()

        test_csrf_protection(user)

        test_refresh_token_reuse(
            user,
            old_token,
            old_record,
        )

        print(
            "\nAll refresh API tests passed successfully."
        )

    finally:
        user.delete()


if __name__ == "__main__":
    run_refresh_api_tests()
