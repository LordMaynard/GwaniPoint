
"""
Serializers for GWANI POINT payments.
"""

from rest_framework import serializers

from payments.models import Payment


class PaymentCheckoutRequestSerializer(serializers.Serializer):
    """
    Validate the payment method selected by a customer.
    """

    payment_method = serializers.ChoiceField(
        choices=Payment.PaymentMethod.choices,
    )


class PaymentSerializer(serializers.ModelSerializer):
    """
    Return safe payment information to the frontend.
    """

    class Meta:
        model = Payment

        fields = [
            "id",
            "transaction_reference",
            "payment_method",
            "currency",
            "service_amount_kobo",
            "platform_commission_kobo",
            "provider_net_kobo",
            "processing_fee_kobo",
            "quoted_charge_amount_kobo",
            "charged_amount_kobo",
            "status",
            "checkout_url",
            "paid_at",
            "expires_at",
            "created_at",
        ]

        read_only_fields = fields
