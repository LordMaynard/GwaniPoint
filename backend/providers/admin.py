
"""
Django admin configuration for GWANI POINT providers.
"""

from django.contrib import admin

from providers.models import (
    ProviderProfile,
    ProviderVerification,
    ProviderService,
)


@admin.register(ProviderProfile)
class ProviderProfileAdmin(admin.ModelAdmin):
    list_display = (
        "business_name",
        "user",
        "city",
        "state",
        "verification_status",
        "is_available",
        "created_at",
    )

    list_filter = (
        "verification_status",
        "is_available",
        "city",
        "state",
    )

    search_fields = (
        "business_name",
        "user__email",
        "user__first_name",
        "user__last_name",
        "business_address",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = (
        "-created_at",
    )

    list_per_page = 25

    fieldsets = (
        (
            "Provider Account",
            {
                "fields": (
                    "user",
                    "business_name",
                    "bio",
                    "profile_photo",
                ),
            },
        ),
        (
            "Business Location",
            {
                "fields": (
                    "business_address",
                    "city",
                    "state",
                    "country",
                ),
            },
        ),
        (
            "Professional Information",
            {
                "fields": (
                    "years_of_experience",
                    "is_available",
                ),
            },
        ),
        (
            "Verification",
            {
                "fields": (
                    "verification_status",
                ),
            },
        ),
        (
            "Record Information",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                ),
                "classes": (
                    "collapse",
                ),
            },
        ),
    )


@admin.register(ProviderVerification)
class ProviderVerificationAdmin(admin.ModelAdmin):
    list_display = (
        "provider",
        "document_type",
        "review_status",
        "submitted_at",
        "reviewed_by",
        "reviewed_at",
    )

    list_filter = (
        "document_type",
        "review_status",
        "submitted_at",
    )

    search_fields = (
        "provider__business_name",
        "provider__user__email",
        "review_notes",
    )

    readonly_fields = (
        "submitted_at",
        "reviewed_at",
    )

    ordering = (
        "-submitted_at",
    )

    list_per_page = 25

    fieldsets = (
        (
            "Submitted Document",
            {
                "fields": (
                    "provider",
                    "document_type",
                    "document_file",
                    "submitted_at",
                ),
            },
        ),
        (
            "Administrator Review",
            {
                "fields": (
                    "review_status",
                    "review_notes",
                    "reviewed_by",
                    "reviewed_at",
                ),
            },
        ),
    )


@admin.register(ProviderService)
class ProviderServiceAdmin(admin.ModelAdmin):
    list_display = (
        "provider",
        "service",
        "pricing_type",
        "fixed_price_kobo",
        "is_active",
        "created_at",
    )

    list_filter = (
        "pricing_type",
        "is_active",
        "service__category",
    )

    search_fields = (
        "provider__business_name",
        "provider__user__email",
        "service__name",
        "service__category__name",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = (
        "-created_at",
    )

    list_per_page = 25

    autocomplete_fields = (
        "provider",
        "service",
    )

    fieldsets = (
        (
            "Provider and Service",
            {
                "fields": (
                    "provider",
                    "service",
                    "description",
                ),
            },
        ),
        (
            "Pricing",
            {
                "fields": (
                    "pricing_type",
                    "fixed_price_kobo",
                ),
            },
        ),
        (
            "Listing Status",
            {
                "fields": (
                    "is_active",
                ),
            },
        ),
        (
            "Record Information",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                ),
                "classes": (
                    "collapse",
                ),
            },
        ),
    )
