
"""
Payment calculation services for GWANI POINT.

All monetary values are stored and calculated in kobo
to avoid floating-point rounding errors.
"""

from django.core.exceptions import ValidationError


# GWANI POINT earns 10% of the agreed service amount.
PLATFORM_COMMISSION_PERCENT = 10


def calculate_payment_amounts(*, service_amount_kobo):
    """
    Calculate the platform commission and provider's net earnings.

    Args:
        service_amount_kobo: Agreed service price in kobo.

    Returns:
        A dictionary containing:
            service_amount_kobo
            platform_commission_kobo
            provider_net_kobo

    Commission is rounded to the nearest kobo.
    Half-kobo values are rounded upwards.

    Payment-processing fees are deliberately excluded.
    They will be recorded separately using verified gateway data.
    """

    if (
        isinstance(service_amount_kobo, bool)
        or not isinstance(service_amount_kobo, int)
    ):
        raise ValidationError(
            "The service amount must be a whole number of kobo."
        )

    if service_amount_kobo <= 0:
        raise ValidationError(
            "The service amount must be greater than zero."
        )

    # Integer arithmetic avoids floating-point inaccuracies.
    commission_kobo = (
        service_amount_kobo * PLATFORM_COMMISSION_PERCENT + 50
    ) // 100

    provider_net_kobo = service_amount_kobo - commission_kobo

    return {
        "service_amount_kobo": service_amount_kobo,
        "platform_commission_kobo": commission_kobo,
        "provider_net_kobo": provider_net_kobo,
    }
