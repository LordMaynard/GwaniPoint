
"""
Django Admin configuration for the GWANI POINT catalogue.
"""

from django.contrib import admin

from catalog.models import Service, ServiceCategory


@admin.register(ServiceCategory)
class ServiceCategoryAdmin(admin.ModelAdmin):
    """Admin configuration for service categories."""

    list_display = (
        "name",
        "slug",
        "is_active",
        "display_order",
        "created_at",
    )

    list_filter = (
        "is_active",
        "created_at",
    )

    search_fields = (
        "name",
        "description",
        "slug",
    )

    prepopulated_fields = {
        "slug": ("name",),
    }

    ordering = (
        "display_order",
        "name",
    )


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    """Admin configuration for individual services."""

    list_display = (
        "name",
        "category",
        "is_active",
        "is_featured",
        "display_order",
        "created_at",
    )

    list_filter = (
        "category",
        "is_active",
        "is_featured",
        "created_at",
    )

    search_fields = (
        "name",
        "description",
        "slug",
        "category__name",
    )

    prepopulated_fields = {
        "slug": ("name",),
    }

    autocomplete_fields = (
        "category",
    )

    ordering = (
        "category",
        "display_order",
        "name",
    )


