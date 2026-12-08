
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.contrib.auth import get_user_model
from accounts.services.token_service import (
    issue_refresh_session,
    rotate_refresh_token,
    revoke_refresh_token,
    InvalidRefreshToken,
)

User = get_user_model()
user = User.objects.filter(is_superuser=True).first()

assert user is not None, "Administrator account not found."

# 1. Create a refresh-token session.
token1, record1 = issue_refresh_session(user, "GWANI POINT test")

# 2. Rotate the refresh token.
token2, record2 = rotate_refresh_token(token1, "GWANI POINT test")

record1.refresh_from_db()

assert record1.is_revoked
assert record1.replaced_by_id == record2.id
assert not record2.is_revoked

# 3. Attempt to reuse the old token.
reuse_detected = False

try:
    rotate_refresh_token(token1, "GWANI POINT test")
except InvalidRefreshToken:
    reuse_detected = True

assert reuse_detected, "Old-token reuse was not detected."

# 4. Confirm reuse revoked the replacement token.
record2.refresh_from_db()
assert record2.is_revoked

# 5. Test logout revocation.
token3, record3 = issue_refresh_session(
    user,
    "GWANI POINT logout test"
)

assert revoke_refresh_token(token3)

record3.refresh_from_db()
assert record3.is_revoked

print("Refresh-token lifecycle tests passed!")
print("Session creation: passed")
print("Token rotation: passed")
print("Old-token revocation: passed")
print("Reuse detection and family revocation: passed")
print("Logout revocation: passed")
