
import os
import django
import uuid

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.contrib.auth import get_user_model
from rest_framework.test import APIClient


User = get_user_model()
client = APIClient(HTTP_HOST="localhost")

unique_id = uuid.uuid4().hex[:12]

password = "GwaniPoint!Secure2026Test"


def registration_data(role, email):
    return {
        "email": email,
        "first_name": "API",
        "last_name": "Tester",
        "phone_number": None,
        "role": role,
        "password": password,
        "password_confirm": password,
    }


created_user_ids = []

try:
    # 1. Register a customer.
    customer_email = f"customer-{unique_id}@example.com"

    response = client.post(
        "/api/auth/register/",
        registration_data("CUSTOMER", customer_email),
        format="json",
    )

    assert response.status_code == 201, response.data

    customer = User.objects.get(email=customer_email)
    created_user_ids.append(customer.pk)

    assert customer.role == User.Role.CUSTOMER
    assert customer.check_password(password)

    print("Customer API registration: passed")

    # 2. Register a service provider.
    provider_email = f"provider-{unique_id}@example.com"

    response = client.post(
        "/api/auth/register/",
        registration_data("PROVIDER", provider_email),
        format="json",
    )

    assert response.status_code == 201, response.data

    provider = User.objects.get(email=provider_email)
    created_user_ids.append(provider.pk)

    assert provider.role == User.Role.PROVIDER
    assert provider.check_password(password)

    print("Provider API registration: passed")

    # 3. Attempt duplicate registration.
    response = client.post(
        "/api/auth/register/",
        registration_data("CUSTOMER", customer_email),
        format="json",
    )

    assert response.status_code == 400

    print("Duplicate registration protection: passed")

    # 4. Confirm registration does not automatically log in.
    assert "gwani_access" not in client.cookies
    assert "gwani_refresh" not in client.cookies

    print("No automatic login after registration: passed")

finally:
    User.objects.filter(pk__in=created_user_ids).delete()

print("\nAll registration API tests passed!")
