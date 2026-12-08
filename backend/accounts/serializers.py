
"""
Serializers for GWANI POINT account registration.
"""

from django.contrib.auth.password_validation import validate_password
from django.db import transaction

from rest_framework import serializers

from accounts.models import User
from providers.models import ProviderProfile


class RegistrationSerializer(serializers.ModelSerializer):
    """
    Validates and creates customer and provider accounts.

    Provider accounts automatically receive a ProviderProfile.
    """

    password = serializers.CharField(
        write_only=True,
        required=True,
        trim_whitespace=False,
        style={"input_type": "password"},
    )

    password_confirm = serializers.CharField(
        write_only=True,
        required=True,
        trim_whitespace=False,
        style={"input_type": "password"},
    )

    phone_number = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
        max_length=20,
    )

    class Meta:
        model = User

        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "phone_number",
            "role",
            "password",
            "password_confirm",
        ]

        read_only_fields = ["id"]

        extra_kwargs = {
            "email": {
                "required": True,
            },
            "first_name": {
                "required": True,
            },
            "last_name": {
                "required": True,
            },
            "role": {
                "required": False,
            },
        }

    def validate_email(self, value):
        email = value.strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError(
                "An account with this email address already exists."
            )

        return email

    def validate_phone_number(self, value):
        if not value:
            return None

        value = value.strip()

        if User.objects.filter(phone_number=value).exists():
            raise serializers.ValidationError(
                "An account with this phone number already exists."
            )

        return value

    def validate(self, attrs):
        password = attrs.get("password")
        password_confirm = attrs.get("password_confirm")

        if password != password_confirm:
            raise serializers.ValidationError({
                "password_confirm": "The passwords do not match."
            })

        # Customer is the default role when none is supplied.
        role = attrs.get("role", User.Role.CUSTOMER)

        if role not in (
            User.Role.CUSTOMER,
            User.Role.PROVIDER,
        ):
            raise serializers.ValidationError({
                "role": "Invalid account role."
            })

        attrs["role"] = role

        # Validate password strength using Django's
        # configured password validators.
        temporary_user = User(
            email=attrs.get("email"),
            first_name=attrs.get("first_name"),
            last_name=attrs.get("last_name"),
        )

        validate_password(password, user=temporary_user)

        return attrs

    @transaction.atomic
    def create(self, validated_data):
        """
        Create the user and, when applicable, their provider profile.

        Both database operations succeed together or are rolled back
        together if an error occurs.
        """

        validated_data.pop("password_confirm")

        password = validated_data.pop("password")

        user = User.objects.create_user(
            password=password,
            **validated_data,
        )

        if user.role == User.Role.PROVIDER:
            ProviderProfile.objects.create(
                user=user,
            )

        return user


class LoginSerializer(serializers.Serializer):
    """
    Validates email and password login requests.
    """

    email = serializers.EmailField(
        required=True,
    )

    password = serializers.CharField(
        required=True,
        write_only=True,
        trim_whitespace=False,
        style={"input_type": "password"},
    )

    def validate_email(self, value):
        return value.strip().lower()
