
"""
Authentication services for GWANI POINT.
"""

from django.contrib.auth import authenticate

from accounts.services.token_service import (
    InvalidRefreshToken,
    issue_refresh_session,
)


class AuthenticationServiceError(Exception):
    """Base exception for authentication failures."""


class InvalidCredentials(AuthenticationServiceError):
    """Raised when login credentials are invalid."""


def authenticate_user(email, password, user_agent=""):
    """
    Authenticate a user and create a refresh-token session.
    """

    email = email.strip().lower()

    user = authenticate(
        username=email,
        password=password,
    )

    if user is None:
        raise InvalidCredentials(
            "Invalid email address or password."
        )

    if not user.is_active:
        raise InvalidCredentials(
            "Invalid email address or password."
        )

    refresh_token, session = issue_refresh_session(
        user=user,
        user_agent=user_agent,
    )

    return {
        "user": user,
        "refresh_token": refresh_token,
        "refresh_session": session,
    }
