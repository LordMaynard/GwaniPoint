
"""
Django Admin configuration for GWANI POINT payments.
"""

from django.contrib import admin

from payments.models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    """
    Allow administrators to inspect and manage payment records.
    """

    list_display = (
        "transaction_reference",
        "booking",
        "customer",
        "provider",
        "payment_method",
        "service_amount_kobo",
        "charged_amount_kobo",
        "status",
        "created_at",
    )

    list_filter = (
        "status",
        "gateway",
        "payment_method",
        "currency",
        "created_at",
    )

    search_fields = (
        "transaction_reference",
        "gateway_transaction_id",
        "gateway_reference",
        "customer__email",
        "provider__email",
    )

    readonly_fields = (
        "transaction_reference",
        "booking",
        "customer",
        "provider",
        "gateway",
        "payment_method",
        "currency",
        "service_amount_kobo",
        "platform_commission_kobo",
        "provider_net_kobo",
        "processing_fee_kobo",
        "quoted_charge_amount_kobo",
        "charged_amount_kobo",
        "gateway_transaction_id",
        "gateway_reference",
        "checkout_url",
        "paid_at",
        "expires_at",
        "created_at",
        "updated_at",
    )

    ordering = ("-created_at",)

    date_hierarchy = "created_at"

    list_per_page = 25

    def has_add_permission(self, request):
        """
        Payments should be created through the payment workflow.
        """

        return False

    def has_delete_permission(self, request, obj=None):
        """
        Preserve financial records for auditing and reconciliation.
        """

        return False
