
"""
API tests for the GWANI POINT logout endpoint.
"""

import os

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "config.settings",
)

import django

django.setup()


from datetime import timezone as datetime_timezone
from email.utils import parsedate_to_datetime

from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone

from rest_framework.test import APIClient

from accounts.services.token_service import issue_refresh_session


User = get_user_model()


def create_test_client():
    return APIClient(
        enforce_csrf_checks=True,
        HTTP_HOST="localhost",
    )


def obtain_csrf_token(client):
    response = client.get("/api/auth/csrf/")

    assert response.status_code == 200, (
        "CSRF token acquisition failed."
    )

    return response.cookies["csrftoken"].value


def set_authentication_cookies(client, refresh_token):
    client.cookies[
        settings.JWT_REFRESH_COOKIE_NAME
    ] = refresh_token

    client.cookies[
        settings.JWT_REFRESH_COOKIE_NAME
    ]["path"] = settings.JWT_REFRESH_COOKIE_PATH

    client.cookies[
        settings.JWT_ACCESS_COOKIE_NAME
    ] = "test-access-token"

    client.cookies[
        settings.JWT_ACCESS_COOKIE_NAME
    ]["path"] = settings.JWT_ACCESS_COOKIE_PATH


def assert_cookie_deleted(response, cookie_name):
    assert cookie_name in response.cookies, (
        f"{cookie_name} was not included in the response."
    )

    cookie = response.cookies[cookie_name]

    max_age = cookie.get("max-age")
    expires = cookie.get("expires")

    is_deleted_by_max_age = max_age == "0"
    is_deleted_by_expiry = False

    if expires:
        expiry_date = parsedate_to_datetime(expires)

        if expiry_date.tzinfo is None:
            expiry_date = expiry_date.replace(
                tzinfo=datetime_timezone.utc
            )

        is_deleted_by_expiry = (
            expiry_date <= timezone.now()
        )

    assert (
        is_deleted_by_max_age or is_deleted_by_expiry
    ), f"{cookie_name} was not expired or deleted."


def assert_authentication_cookies_cleared(response):
    assert_cookie_deleted(
        response,
        settings.JWT_ACCESS_COOKIE_NAME,
    )

    assert_cookie_deleted(
        response,
        settings.JWT_REFRESH_COOKIE_NAME,
    )

    print("Authentication cookies cleared: passed")


def test_successful_logout(user):
    client = create_test_client()

    refresh_token, refresh_record = issue_refresh_session(
        user=user,
        user_agent="GWANI POINT logout API test",
    )

    set_authentication_cookies(
        client,
        refresh_token,
    )

    csrf_token = obtain_csrf_token(client)

    response = client.post(
        "/api/auth/logout/",
        data={},
        format="json",
        HTTP_X_CSRFTOKEN=csrf_token,
    )

    assert response.status_code == 200, (
        f"Expected 200, received {response.status_code}: "
        f"{response.data}"
    )

    assert response.data["message"] == "Logout successful."

    print("Successful logout response: passed")

    refresh_record.refresh_from_db()

    assert refresh_record.is_revoked, (
        "The refresh-token session was not revoked."
    )

    print("Refresh-token session revocation: passed")

    assert_authentication_cookies_cleared(response)

    assert settings.JWT_ACCESS_COOKIE_NAME not in response.data
    assert settings.JWT_REFRESH_COOKIE_NAME not in response.data

    print("JWT tokens excluded from response body: passed")


def test_logout_without_refresh_token():
    client = create_test_client()

    csrf_token = obtain_csrf_token(client)

    response = client.post(
        "/api/auth/logout/",
        data={},
        format="json",
        HTTP_X_CSRFTOKEN=csrf_token,
    )

    assert response.status_code == 200, (
        f"Expected 200, received {response.status_code}."
    )

    assert response.data["message"] == "Logout successful."

    assert_authentication_cookies_cleared(response)

    print("Logout without refresh token: passed")


def test_logout_with_invalid_refresh_token():
    client = create_test_client()

    set_authentication_cookies(
        client,
        "invalid-refresh-token",
    )

    csrf_token = obtain_csrf_token(client)

    response = client.post(
        "/api/auth/logout/",
        data={},
        format="json",
        HTTP_X_CSRFTOKEN=csrf_token,
    )

    assert response.status_code == 200, (
        f"Expected 200, received {response.status_code}."
    )

    assert response.data["message"] == "Logout successful."

    assert_authentication_cookies_cleared(response)

    print("Logout with invalid refresh token: passed")


def test_logout_csrf_protection(user):
    client = create_test_client()

    refresh_token, refresh_record = issue_refresh_session(
        user=user,
        user_agent="GWANI POINT CSRF test",
    )

    set_authentication_cookies(
        client,
        refresh_token,
    )

    response = client.post(
        "/api/auth/logout/",
        data={},
        format="json",
    )

    assert response.status_code == 403, (
        f"Expected 403, received {response.status_code}."
    )

    refresh_record.refresh_from_db()

    assert not refresh_record.is_revoked, (
        "The refresh token was revoked despite failed CSRF validation."
    )

    print("Logout CSRF protection: passed")


def test_repeated_logout(user):
    client = create_test_client()

    refresh_token, refresh_record = issue_refresh_session(
        user=user,
        user_agent="GWANI POINT repeated logout test",
    )

    set_authentication_cookies(
        client,
        refresh_token,
    )

    csrf_token = obtain_csrf_token(client)

    first_response = client.post(
        "/api/auth/logout/",
        data={},
        format="json",
        HTTP_X_CSRFTOKEN=csrf_token,
    )

    assert first_response.status_code == 200

    second_response = client.post(
        "/api/auth/logout/",
        data={},
        format="json",
        HTTP_X_CSRFTOKEN=csrf_token,
    )

    assert second_response.status_code == 200, (
        "Repeated logout should remain successful."
    )

    assert second_response.data["message"] == "Logout successful."

    refresh_record.refresh_from_db()

    assert refresh_record.is_revoked

    print("Repeated logout: passed")


def run_logout_api_tests():
    print("\nRunning GWANI POINT logout API tests...\n")

    user = User.objects.create_user(
        email="logout-test@gwanipoint.local",
        password="TestPassword123!Secure",
        first_name="Logout",
        last_name="Tester",
    )

    try:
        test_successful_logout(user)
        test_logout_without_refresh_token()
        test_logout_with_invalid_refresh_token()
        test_logout_csrf_protection(user)
        test_repeated_logout(user)

    finally:
        user.delete()

    print("\nAll logout API tests passed successfully.")


if __name__ == "__main__":
    run_logout_api_tests()
