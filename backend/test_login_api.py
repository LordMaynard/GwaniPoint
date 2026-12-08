
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from accounts.models import RefreshTokenRecord


User = get_user_model()


def run_login_api_tests():
    email = "login_api_test@example.com"
    password = "TestPassword@12345"

    # Remove any leftover test account from an earlier run.
    User.objects.filter(email=email).delete()

    user = User.objects.create_user(
        email=email,
        password=password,
        first_name="Login",
        last_name="Tester",
    )

    client = APIClient(
        enforce_csrf_checks=True,
        HTTP_HOST="localhost",
    )

    try:
        # 1. Obtain the initial CSRF token.
        csrf_response = client.get("/api/auth/csrf/")

        assert csrf_response.status_code == 200, (
            f"CSRF endpoint failed: {csrf_response.status_code}"
        )

        csrf_token = csrf_response.json()["csrfToken"]

        assert client.cookies.get("csrftoken") is not None, (
            "CSRF cookie was not created."
        )

        print("CSRF token acquisition: passed")

        # 2. Test valid login.
        login_response = client.post(
            "/api/auth/login/",
            {
                "email": email,
                "password": password,
            },
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        assert login_response.status_code == 200, (
            f"Valid login failed: {login_response.status_code} "
            f"- {login_response.content.decode()}"
        )

        print("Valid login: passed")

        # 3. Verify user information in the response.
        response_data = login_response.json()

        assert response_data["user"]["email"] == email

        print("User information response: passed")

        # 4. Verify JWT cookies are HttpOnly.
        access_cookie = login_response.cookies.get(
            settings.JWT_ACCESS_COOKIE_NAME
        )

        refresh_cookie = login_response.cookies.get(
            settings.JWT_REFRESH_COOKIE_NAME
        )

        assert access_cookie is not None, "Access cookie was not set."
        assert refresh_cookie is not None, "Refresh cookie was not set."

        assert access_cookie["httponly"], (
            "Access token cookie is not HttpOnly."
        )

        assert refresh_cookie["httponly"], (
            "Refresh token cookie is not HttpOnly."
        )

        print("HttpOnly cookie protection: passed")

        # 5. Verify cookie expiry and paths.
        assert int(access_cookie["max-age"]) == (
            settings.JWT_ACCESS_TOKEN_LIFETIME_SECONDS
        )

        assert int(refresh_cookie["max-age"]) == (
            settings.JWT_REFRESH_TOKEN_LIFETIME_SECONDS
        )

        assert access_cookie["path"] == (
            settings.JWT_ACCESS_COOKIE_PATH
        )

        assert refresh_cookie["path"] == (
            settings.JWT_REFRESH_COOKIE_PATH
        )

        print("Cookie expiry and paths: passed")

        # 6. Verify JWT tokens are not returned in the JSON body.
        assert "access_token" not in response_data
        assert "refresh_token" not in response_data
        assert "access" not in response_data
        assert "refresh" not in response_data

        print("JWT tokens excluded from response body: passed")

        # 7. Verify that a refresh session was saved in the database.
        refresh_session_exists = RefreshTokenRecord.objects.filter(
            user=user,
            revoked_at__isnull=True,
        ).exists()

        assert refresh_session_exists, (
            "Refresh token session was not saved."
        )

        print("Refresh session persistence: passed")

        # 8. Obtain a fresh CSRF token before the next POST request.
        csrf_response = client.get("/api/auth/csrf/")

        assert csrf_response.status_code == 200, (
            "Could not obtain a fresh CSRF token."
        )

        csrf_token = csrf_response.json()["csrfToken"]

        # 9. Test login with an incorrect password.
        bad_password_response = client.post(
            "/api/auth/login/",
            {
                "email": email,
                "password": "WrongPassword@12345",
            },
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        # DRF returns 403 here because the public LoginView has
        # authentication_classes = [] and therefore no
        # WWW-Authenticate header to produce a 401 response.
        assert bad_password_response.status_code == 403, (
            f"Incorrect-password test failed: "
            f"{bad_password_response.status_code} - "
            f"{bad_password_response.content.decode()}"
        )

        print("Incorrect password rejection: passed")

        print("\nAll login API tests passed successfully.")

    finally:
        # Remove the test account and its related refresh sessions.
        user.delete()


if __name__ == "__main__":
    run_login_api_tests()
