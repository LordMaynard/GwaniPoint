
"""
Django admin configuration for GWANI POINT bookings.
"""

from django.contrib import admin

from bookings.models import Booking, BookingCancellation


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "customer",
        "provider",
        "service",
        "scheduled_date",
        "scheduled_time",
        "agreed_price_kobo",
        "status",
        "created_at",
    )

    list_filter = (
        "status",
        "scheduled_date",
        "created_at",
    )

    search_fields = (
        "customer__email",
        "provider__email",
        "service__name",
        "service_address",
        "description",
        "cancellation_reason",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = ("-created_at",)

    date_hierarchy = "created_at"


@admin.register(BookingCancellation)
class BookingCancellationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "booking",
        "requested_by",
        "status",
        "requested_at",
        "reviewed_by",
        "reviewed_at",
    )

    list_filter = (
        "status",
        "requested_at",
        "reviewed_at",
    )

    search_fields = (
        "booking__id",
        "requested_by__email",
        "reviewed_by__email",
        "reason",
        "review_note",
    )

    # Cancellation records are audit records.
    # Administrators can inspect them but cannot modify them here.
    readonly_fields = (
        "booking",
        "requested_by",
        "reason",
        "status",
        "previous_booking_status",
        "requested_at",
        "reviewed_by",
        "review_note",
        "reviewed_at",
    )

    ordering = ("-requested_at",)

    def has_add_permission(self, request):
        # Cancellation records must be created through the booking service.
        return False

    def has_delete_permission(self, request, obj=None):
        # Preserve cancellation history for auditing.
        return False
