
"""
Refresh-token lifecycle management for GWANI POINT.
"""

from datetime import datetime, timezone as datetime_timezone
from uuid import UUID

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from accounts.models import RefreshTokenRecord
from accounts.tokens import (
    TokenValidationError,
    create_refresh_token,
    decode_token,
)


User = get_user_model()


class TokenServiceError(Exception):
    """Base exception for refresh-token service errors."""


class InvalidRefreshToken(TokenServiceError):
    """Raised when a refresh token cannot be accepted."""


def _get_expiration(payload):
    return datetime.fromtimestamp(
        payload["exp"],
        tz=datetime_timezone.utc,
    )


def issue_refresh_session(user, user_agent=""):
    """Create a refresh token and save its session record."""

    if not user.is_active:
        raise InvalidRefreshToken("This account is inactive.")

    raw_token = create_refresh_token(user)

    payload = decode_token(
        raw_token,
        expected_type="refresh",
    )

    record = RefreshTokenRecord.objects.create(
        jti=UUID(payload["jti"]),
        family_id=UUID(payload["jti"]),
        user=user,
        expires_at=_get_expiration(payload),
        user_agent=user_agent[:512],
    )

    return raw_token, record


def rotate_refresh_token(raw_token, user_agent=""):
    """
    Rotate a refresh token.

    Reuse of an already-rotated token revokes its active token family.
    """

    try:
        payload = decode_token(
            raw_token,
            expected_type="refresh",
        )
        token_jti = UUID(payload["jti"])

    except (TokenValidationError, ValueError, KeyError, TypeError) as error:
        raise InvalidRefreshToken(
            "Invalid or expired refresh token."
        ) from error

    error_message = None
    result = None

    with transaction.atomic():
        try:
            record = (
                RefreshTokenRecord.objects
                .select_for_update()
                .select_related("user")
                .get(jti=token_jti)
            )

        except RefreshTokenRecord.DoesNotExist as error:
            raise InvalidRefreshToken(
                "Refresh session not found."
            ) from error

        if str(record.user_id) != str(payload["sub"]):
            raise InvalidRefreshToken(
                "Refresh token does not match its session."
            )

        if record.is_revoked:
            if record.replaced_by_id is not None:
                RefreshTokenRecord.objects.filter(
                    family_id=record.family_id,
                    revoked_at__isnull=True,
                ).update(
                    revoked_at=timezone.now()
                )

            error_message = (
                "Refresh token has already been used or revoked."
            )

        elif record.is_expired:
            record.revoked_at = timezone.now()
            record.save(update_fields=["revoked_at"])

            error_message = "Refresh token has expired."

        elif not record.user.is_active:
            RefreshTokenRecord.objects.filter(
                family_id=record.family_id,
                revoked_at__isnull=True,
            ).update(
                revoked_at=timezone.now()
            )

            error_message = "This account is inactive."

        else:
            new_raw_token = create_refresh_token(record.user)

            new_payload = decode_token(
                new_raw_token,
                expected_type="refresh",
            )

            new_record = RefreshTokenRecord.objects.create(
                jti=UUID(new_payload["jti"]),
                family_id=record.family_id,
                user=record.user,
                expires_at=_get_expiration(new_payload),
                user_agent=user_agent[:512],
            )

            record.revoked_at = timezone.now()
            record.last_used_at = timezone.now()
            record.replaced_by = new_record

            record.save(
                update_fields=[
                    "revoked_at",
                    "last_used_at",
                    "replaced_by",
                ]
            )

            result = (new_raw_token, new_record)

    # Raise only after the transaction commits.
    # This preserves any revocation updates made above.
    if error_message:
        raise InvalidRefreshToken(error_message)

    return result


def revoke_refresh_token(raw_token):
    """Revoke a refresh token during logout."""

    try:
        payload = decode_token(
            raw_token,
            expected_type="refresh",
        )

        token_jti = UUID(payload["jti"])

    except (TokenValidationError, ValueError, KeyError, TypeError):
        return False

    updated = RefreshTokenRecord.objects.filter(
        jti=token_jti,
        user_id=payload["sub"],
        revoked_at__isnull=True,
    ).update(
        revoked_at=timezone.now()
    )

    return updated > 0


def revoke_all_user_sessions(user):
    """Revoke every active refresh-token session for a user."""

    return RefreshTokenRecord.objects.filter(
        user=user,
        revoked_at__isnull=True,
    ).update(
        revoked_at=timezone.now()
    )
