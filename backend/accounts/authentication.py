
"""
JWT cookie authentication for GWANI POINT.
"""

from django.contrib.auth import get_user_model
from rest_framework.authentication import BaseAuthentication, CSRFCheck
from rest_framework.exceptions import AuthenticationFailed

from accounts.tokens import TokenValidationError, decode_token


User = get_user_model()


class JWTCookieAuthentication(BaseAuthentication):
    """
    Authenticate API requests using the HttpOnly access-token cookie.

    Unsafe requests must also pass Django's CSRF validation.
    """

    def enforce_csrf(self, request):
        """
        Apply Django's CSRF protection to authenticated requests.
        """

        def dummy_get_response(request):
            return None

        check = CSRFCheck(dummy_get_response)

        # Django's underlying HttpRequest is required here.
        django_request = request._request

        check.process_request(django_request)

        reason = check.process_view(
            django_request,
            None,
            (),
            {},
        )

        if reason:
            raise AuthenticationFailed(
                f"CSRF validation failed: {reason}"
            )

    def authenticate(self, request):
        raw_token = request.COOKIES.get("gwani_access")

        if not raw_token:
            return None

        try:
            payload = decode_token(
                raw_token,
                expected_type="access",
            )

        except TokenValidationError as error:
            raise AuthenticationFailed(
                "Invalid or expired authentication token."
            ) from error

        try:
            user_id = int(payload["sub"])

        except (KeyError, ValueError, TypeError) as error:
            raise AuthenticationFailed(
                "Invalid authentication token."
            ) from error

        try:
            user = User.objects.get(pk=user_id)

        except User.DoesNotExist as error:
            raise AuthenticationFailed(
                "User account not found."
            ) from error

        if not user.is_active:
            raise AuthenticationFailed(
                "This account is inactive."
            )

        # Require CSRF validation for cookie-authenticated requests.
        self.enforce_csrf(request)

        return user, payload

    def authenticate_header(self, request):
        return "Bearer"
