
"""
Serializers for the GWANI POINT service catalogue.

These serializers convert catalogue database records
into JSON responses for the frontend.
"""

from rest_framework import serializers

from catalog.models import Service, ServiceCategory


class ServiceSerializer(serializers.ModelSerializer):
    """Serialize individual services."""

    category_name = serializers.CharField(
        source="category.name",
        read_only=True,
    )

    category_slug = serializers.CharField(
        source="category.slug",
        read_only=True,
    )

    class Meta:
        model = Service

        fields = [
            "id",
            "category",
            "category_name",
            "category_slug",
            "name",
            "slug",
            "description",
            "is_active",
            "is_featured",
            "display_order",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields


class ServiceCategorySerializer(serializers.ModelSerializer):
    """Serialize categories together with their active services."""

    services = serializers.SerializerMethodField()

    service_count = serializers.SerializerMethodField()

    class Meta:
        model = ServiceCategory

        fields = [
            "id",
            "name",
            "slug",
            "description",
            "is_active",
            "display_order",
            "service_count",
            "services",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields

    def get_services(self, obj):
        """Return active services belonging to this category."""

        active_services = obj.services.filter(
            is_active=True,
        ).order_by(
            "display_order",
            "name",
        )

        return ServiceSerializer(
            active_services,
            many=True,
            context=self.context,
        ).data

    def get_service_count(self, obj):
        """Return the number of active services in this category."""

        return obj.services.filter(
            is_active=True,
        ).count()
