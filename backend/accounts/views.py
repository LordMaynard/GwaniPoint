
"""
Authentication-related views for GWANI POINT.
"""

from django.conf import settings
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET

from rest_framework import generics, status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.authentication import JWTCookieAuthentication
from accounts.serializers import (
    LoginSerializer,
    RegistrationSerializer,
)
from accounts.services.auth_service import (
    authenticate_user,
    InvalidCredentials,
)
from accounts.services.token_service import (
    rotate_refresh_token,
    revoke_refresh_token,
    InvalidRefreshToken,
)
from accounts.tokens import create_access_token


@require_GET
@ensure_csrf_cookie
@never_cache
def csrf_token_view(request):
    """
    Set the CSRF cookie and return a token for the frontend.
    """

    return JsonResponse({
        "csrfToken": get_token(request),
    })


class CurrentUserView(APIView):
    """
    Return the profile of the currently authenticated user.

    Authentication is handled by JWTCookieAuthentication.
    """

    def get(self, request):
        user = request.user

        return Response(
            {
                "user": {
                    "id": user.pk,
                    "email": user.email,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                    "phone_number": user.phone_number,
                    "role": user.role,
                    "phone_verified": user.phone_verified,
                },
            },
            status=status.HTTP_200_OK,
        )


class RegistrationView(generics.GenericAPIView):
    """
    Register a new GWANI POINT customer or service provider.
    """

    serializer_class = RegistrationSerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request, *args, **kwargs):
        JWTCookieAuthentication().enforce_csrf(request)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.save()

        return Response(
            {
                "message": "Your account has been created successfully.",
                "user": {
                    "id": user.pk,
                    "email": user.email,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                    "phone_number": user.phone_number,
                    "role": user.role,
                },
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """
    Authenticate a user and issue JWT cookies.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        JWTCookieAuthentication().enforce_csrf(request)

        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            result = authenticate_user(
                email=serializer.validated_data["email"],
                password=serializer.validated_data["password"],
                user_agent=request.META.get(
                    "HTTP_USER_AGENT",
                    "",
                ),
            )

        except InvalidCredentials as error:
            raise AuthenticationFailed(
                "Invalid email address or password."
            ) from error

        user = result["user"]
        refresh_token = result["refresh_token"]

        access_token = create_access_token(user)

        response = Response(
            {
                "message": "Login successful.",
                "user": {
                    "id": user.pk,
                    "email": user.email,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                    "phone_number": user.phone_number,
                    "role": user.role,
                },
            },
            status=status.HTTP_200_OK,
        )

        response.set_cookie(
            key=settings.JWT_ACCESS_COOKIE_NAME,
            value=access_token,
            max_age=settings.JWT_ACCESS_TOKEN_LIFETIME_SECONDS,
            httponly=settings.JWT_COOKIE_HTTP_ONLY,
            secure=settings.JWT_COOKIE_SECURE,
            samesite=settings.JWT_COOKIE_SAME_SITE,
            path=settings.JWT_ACCESS_COOKIE_PATH,
        )

        response.set_cookie(
            key=settings.JWT_REFRESH_COOKIE_NAME,
            value=refresh_token,
            max_age=settings.JWT_REFRESH_TOKEN_LIFETIME_SECONDS,
            httponly=settings.JWT_COOKIE_HTTP_ONLY,
            secure=settings.JWT_COOKIE_SECURE,
            samesite=settings.JWT_COOKIE_SAME_SITE,
            path=settings.JWT_REFRESH_COOKIE_PATH,
        )

        return response


class RefreshTokenView(APIView):
    """
    Rotate a refresh token and issue new authentication cookies.

    The refresh token is read from its HttpOnly cookie.
    Raw tokens are never returned in the response body.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def clear_authentication_cookies(self, response):
        """
        Remove authentication cookies from the browser.
        """

        response.delete_cookie(
            key=settings.JWT_ACCESS_COOKIE_NAME,
            path=settings.JWT_ACCESS_COOKIE_PATH,
            samesite=settings.JWT_COOKIE_SAME_SITE,
        )

        response.delete_cookie(
            key=settings.JWT_REFRESH_COOKIE_NAME,
            path=settings.JWT_REFRESH_COOKIE_PATH,
            samesite=settings.JWT_COOKIE_SAME_SITE,
        )

        return response

    def post(self, request):
        JWTCookieAuthentication().enforce_csrf(request)

        raw_refresh_token = request.COOKIES.get(
            settings.JWT_REFRESH_COOKIE_NAME
        )

        if not raw_refresh_token:
            response = Response(
                {
                    "detail": (
                        "Refresh token is missing. Please log in again."
                    )
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )

            return self.clear_authentication_cookies(response)

        try:
            new_refresh_token, refresh_record = rotate_refresh_token(
                raw_token=raw_refresh_token,
                user_agent=request.META.get(
                    "HTTP_USER_AGENT",
                    "",
                ),
            )

        except InvalidRefreshToken:
            response = Response(
                {
                    "detail": (
                        "Your session is invalid or has expired. "
                        "Please log in again."
                    )
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )

            return self.clear_authentication_cookies(response)

        user = refresh_record.user

        new_access_token = create_access_token(user)

        response = Response(
            {
                "message": "Session refreshed successfully.",
                "user": {
                    "id": user.pk,
                    "email": user.email,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                    "phone_number": user.phone_number,
                    "role": user.role,
                },
            },
            status=status.HTTP_200_OK,
        )

        response.set_cookie(
            key=settings.JWT_ACCESS_COOKIE_NAME,
            value=new_access_token,
            max_age=settings.JWT_ACCESS_TOKEN_LIFETIME_SECONDS,
            httponly=settings.JWT_COOKIE_HTTP_ONLY,
            secure=settings.JWT_COOKIE_SECURE,
            samesite=settings.JWT_COOKIE_SAME_SITE,
            path=settings.JWT_ACCESS_COOKIE_PATH,
        )

        response.set_cookie(
            key=settings.JWT_REFRESH_COOKIE_NAME,
            value=new_refresh_token,
            max_age=settings.JWT_REFRESH_TOKEN_LIFETIME_SECONDS,
            httponly=settings.JWT_COOKIE_HTTP_ONLY,
            secure=settings.JWT_COOKIE_SECURE,
            samesite=settings.JWT_COOKIE_SAME_SITE,
            path=settings.JWT_REFRESH_COOKIE_PATH,
        )

        return response


class LogoutView(APIView):
    """
    Log out the current session.

    Revoke the refresh token and clear both authentication cookies.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def clear_authentication_cookies(self, response):
        """
        Remove authentication cookies from the browser.
        """

        response.delete_cookie(
            key=settings.JWT_ACCESS_COOKIE_NAME,
            path=settings.JWT_ACCESS_COOKIE_PATH,
            samesite=settings.JWT_COOKIE_SAME_SITE,
        )

        response.delete_cookie(
            key=settings.JWT_REFRESH_COOKIE_NAME,
            path=settings.JWT_REFRESH_COOKIE_PATH,
            samesite=settings.JWT_COOKIE_SAME_SITE,
        )

        return response

    def post(self, request):
        JWTCookieAuthentication().enforce_csrf(request)

        raw_refresh_token = request.COOKIES.get(
            settings.JWT_REFRESH_COOKIE_NAME
        )

        if raw_refresh_token:
            revoke_refresh_token(raw_refresh_token)

        response = Response(
            {
                "message": "Logout successful.",
            },
            status=status.HTTP_200_OK,
        )

        return self.clear_authentication_cookies(response)
