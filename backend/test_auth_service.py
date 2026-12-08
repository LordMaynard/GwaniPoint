
import os
import django
import uuid

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.contrib.auth import get_user_model
from accounts.services.auth_service import (
    authenticate_user,
    InvalidCredentials,
)
from accounts.tokens import decode_token


User = get_user_model()

unique_id = uuid.uuid4().hex[:12]
email = f"auth-test-{unique_id}@example.com"
password = "GwaniPoint!Secure2026Test"

user = User.objects.create_user(
    email=email,
    password=password,
    first_name="Auth",
    last_name="Tester",
)

try:
    # 1. Test successful authentication.
    result = authenticate_user(
        email,
        password,
        "GWANI POINT authentication test",
    )

    assert result["user"].pk == user.pk

    print("Valid login credentials: passed")

    # 2. Verify the refresh token.
    payload = decode_token(
        result["refresh_token"],
        expected_type="refresh",
    )

    assert payload["sub"] == str(user.pk)

    print("Refresh-token generation: passed")

    # 3. Verify the database session.
    session = result["refresh_session"]

    assert session.user_id == user.pk
    assert not session.is_revoked

    print("Refresh session creation: passed")

    # 4. Test incorrect password.
    invalid_password_detected = False

    try:
        authenticate_user(email, "WrongPassword123!")
    except InvalidCredentials:
        invalid_password_detected = True

    assert invalid_password_detected

    print("Incorrect password rejection: passed")

    # 5. Test incorrect email.
    invalid_email_detected = False

    try:
        authenticate_user(
            f"missing-{unique_id}@example.com",
            password,
        )
    except InvalidCredentials:
        invalid_email_detected = True

    assert invalid_email_detected

    print("Unknown email rejection: passed")

finally:
    user.delete()

print("\nAll authentication service tests passed!")
