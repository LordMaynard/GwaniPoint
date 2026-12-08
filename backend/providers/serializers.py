
"""
Serializers for GWANI POINT provider profiles and service listings.

Includes:
- Private provider self-management serializers.
- Public customer-facing provider discovery serializers.
"""

from rest_framework import serializers

from catalog.models import Service
from catalog.serializers import ServiceSerializer
from providers.models import ProviderProfile, ProviderService


class ProviderProfileSerializer(serializers.ModelSerializer):
    """
    Serializer for an authenticated provider managing their own profile.

    Sensitive verification documents and internal review notes
    are deliberately excluded.
    """

    is_verified = serializers.BooleanField(read_only=True)

    class Meta:
        model = ProviderProfile

        fields = [
            "id",
            "user",
            "business_name",
            "bio",
            "profile_photo",
            "business_address",
            "city",
            "state",
            "country",
            "years_of_experience",
            "verification_status",
            "is_verified",
            "is_available",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "user",
            "verification_status",
            "is_verified",
            "created_at",
            "updated_at",
        ]


class ProviderServiceSerializer(serializers.ModelSerializer):
    """
    Read-only representation of a provider's service listing.
    """

    service = ServiceSerializer(read_only=True)

    provider_id = serializers.IntegerField(
        source="provider.id",
        read_only=True,
    )

    provider_business_name = serializers.CharField(
        source="provider.business_name",
        read_only=True,
    )

    provider_city = serializers.CharField(
        source="provider.city",
        read_only=True,
    )

    provider_state = serializers.CharField(
        source="provider.state",
        read_only=True,
    )

    class Meta:
        model = ProviderService

        fields = [
            "id",
            "provider_id",
            "provider_business_name",
            "provider_city",
            "provider_state",
            "service",
            "pricing_type",
            "fixed_price_kobo",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields


class ProviderServiceCreateSerializer(serializers.Serializer):
    """
    Validate input when a provider creates a service listing.

    Actual creation is handled by the provider service layer.
    """

    service_id = serializers.PrimaryKeyRelatedField(
        source="service",
        queryset=Service.objects.filter(is_active=True),
        required=True,
    )

    pricing_type = serializers.ChoiceField(
        choices=ProviderService.PricingType.choices,
        required=True,
    )

    fixed_price_kobo = serializers.IntegerField(
        min_value=1,
        required=False,
        allow_null=True,
    )

    description = serializers.CharField(
        max_length=2000,
        required=False,
        allow_blank=True,
        default="",
    )

    def validate(self, attrs):
        pricing_type = attrs.get("pricing_type")
        fixed_price_kobo = attrs.get("fixed_price_kobo")

        if pricing_type == ProviderService.PricingType.FIXED:
            if fixed_price_kobo is None:
                raise serializers.ValidationError({
                    "fixed_price_kobo": (
                        "A fixed price is required for fixed-price services."
                    )
                })

        elif pricing_type == ProviderService.PricingType.QUOTE:
            if fixed_price_kobo is not None:
                raise serializers.ValidationError({
                    "fixed_price_kobo": (
                        "Quotation-based services must not have "
                        "a fixed price."
                    )
                })

        return attrs


class ProviderServiceUpdateSerializer(serializers.Serializer):
    """
    Validate input when a provider updates an existing service listing.

    Ownership and business rules are enforced by the service layer.
    """

    pricing_type = serializers.ChoiceField(
        choices=ProviderService.PricingType.choices,
        required=False,
    )

    fixed_price_kobo = serializers.IntegerField(
        min_value=1,
        required=False,
        allow_null=True,
    )

    description = serializers.CharField(
        max_length=2000,
        required=False,
        allow_blank=True,
    )

    def validate(self, attrs):
        pricing_type = attrs.get("pricing_type")
        fixed_price_kobo = attrs.get("fixed_price_kobo")

        if (
            pricing_type == ProviderService.PricingType.QUOTE
            and fixed_price_kobo is not None
        ):
            raise serializers.ValidationError({
                "fixed_price_kobo": (
                    "Quotation-based services must not have "
                    "a fixed price."
                )
            })

        return attrs


class PublicProviderServiceSerializer(serializers.ModelSerializer):
    """
    Read-only service listing exposed to marketplace customers.

    Only active catalogue services and public listing information
    should be returned by the discovery views.
    """

    service = ServiceSerializer(read_only=True)

    class Meta:
        model = ProviderService

        fields = [
            "id",
            "service",
            "pricing_type",
            "fixed_price_kobo",
            "description",
        ]

        read_only_fields = fields


class PublicProviderProfileSerializer(serializers.ModelSerializer):
    """
    Safe public representation of a provider's business profile.

    Account IDs, internal verification status and private documents
    are deliberately excluded.
    """

    is_verified = serializers.BooleanField(read_only=True)

    class Meta:
        model = ProviderProfile

        fields = [
            "id",
            "business_name",
            "bio",
            "profile_photo",
            "business_address",
            "city",
            "state",
            "country",
            "years_of_experience",
            "is_verified",
            "is_available",
        ]

        read_only_fields = fields


class PublicProviderDetailSerializer(PublicProviderProfileSerializer):
    """
    Public provider profile together with active service listings.
    """

    services = serializers.SerializerMethodField()

    class Meta(PublicProviderProfileSerializer.Meta):
        fields = PublicProviderProfileSerializer.Meta.fields + [
            "services",
        ]

        read_only_fields = fields

    def get_services(self, obj):
        """
        Return only active listings for active catalogue services.
        """

        listings = (
            obj.services
            .filter(
                is_active=True,
                service__is_active=True,
            )
            .select_related(
                "service",
                "service__category",
            )
            .order_by(
                "service__display_order",
                "service__name",
            )
        )

        return PublicProviderServiceSerializer(
            listings,
            many=True,
            context=self.context,
        ).data
