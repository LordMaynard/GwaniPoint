
import os
import django
import uuid

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from accounts.models import User
from accounts.serializers import RegistrationSerializer


unique_id = uuid.uuid4().hex[:12]

email = f"registration-test-{unique_id}@example.com"
phone = f"+23480{unique_id[:9]}"

# 1. Test successful registration.
data = {
    "email": email,
    "first_name": "Test",
    "last_name": "Customer",
    "phone_number": phone,
    "role": "CUSTOMER",
    "password": "GwaniPoint!Secure2026Test",
    "password_confirm": "GwaniPoint!Secure2026Test",
}

serializer = RegistrationSerializer(data=data)

assert serializer.is_valid(), serializer.errors

user = serializer.save()

assert user.email == email
assert user.role == User.Role.CUSTOMER
assert user.check_password(data["password"])
assert user.password != data["password"]

print("Account creation: passed")
print("Password hashing: passed")

# 2. Test duplicate email rejection.
duplicate_email_data = {
    **data,
    "phone_number": None,
}

duplicate_email_serializer = RegistrationSerializer(
    data=duplicate_email_data
)

assert not duplicate_email_serializer.is_valid()
assert "email" in duplicate_email_serializer.errors

print("Duplicate email protection: passed")

# 3. Test password confirmation.
mismatch_data = {
    **data,
    "email": f"mismatch-{unique_id}@example.com",
    "phone_number": None,
    "password_confirm": "DifferentPassword!2026",
}

mismatch_serializer = RegistrationSerializer(data=mismatch_data)

assert not mismatch_serializer.is_valid()
assert "password_confirm" in mismatch_serializer.errors

print("Password confirmation: passed")

# 4. Test administrator role protection.
invalid_role_data = {
    **data,
    "email": f"admin-test-{unique_id}@example.com",
    "phone_number": None,
    "role": "ADMIN",
}

invalid_role_serializer = RegistrationSerializer(
    data=invalid_role_data
)

assert not invalid_role_serializer.is_valid()

print("Administrator role protection: passed")

# Remove the temporary test account.
user.delete()

print("\nAll registration serializer tests passed!")
