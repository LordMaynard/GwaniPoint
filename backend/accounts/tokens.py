
"""
JWT token generation and validation for GWANI POINT.
"""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt

from django.conf import settings


class TokenValidationError(Exception):
    """Raised when a JWT token is invalid or expired."""


def generate_token(user, token_type):
    """
    Generate a signed JWT for a user.

    token_type must be either 'access' or 'refresh'.
    """

    if token_type not in ("access", "refresh"):
        raise ValueError("Invalid token type.")

    now = datetime.now(timezone.utc)

    if token_type == "access":
        lifetime = settings.JWT_ACCESS_TOKEN_LIFETIME_SECONDS
    else:
        lifetime = settings.JWT_REFRESH_TOKEN_LIFETIME_SECONDS

    payload = {
        "sub": str(user.pk),
        "token_type": token_type,
        "jti": str(uuid4()),
        "iat": now,
        "exp": now + timedelta(seconds=lifetime),
        "iss": settings.JWT_ISSUER,
    }

    return jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )


def create_access_token(user):
    """Create a short-lived access token."""

    return generate_token(user, "access")


def create_refresh_token(user):
    """Create a longer-lived refresh token."""

    return generate_token(user, "refresh")


def decode_token(token, expected_type=None):
    """
    Verify a JWT signature, issuer and expiration.

    Optionally ensure that the token has the expected type.
    """

    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            issuer=settings.JWT_ISSUER,
            options={
                "require": [
                    "sub",
                    "token_type",
                    "jti",
                    "iat",
                    "exp",
                    "iss",
                ]
            },
        )

        if expected_type and payload["token_type"] != expected_type:
            raise TokenValidationError("Incorrect token type.")

        return payload

    except jwt.InvalidTokenError as error:
        raise TokenValidationError(
            "Invalid or expired authentication token."
        ) from error
