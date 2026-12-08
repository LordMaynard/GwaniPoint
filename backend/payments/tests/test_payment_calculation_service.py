
"""
Tests for GWANI POINT payment calculation services.
"""

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from payments.services.payment_calculation_service import (
    calculate_payment_amounts,
)


class PaymentCalculationServiceTests(SimpleTestCase):

    def test_calculates_ten_percent_platform_commission(self):
        result = calculate_payment_amounts(
            service_amount_kobo=5_000_000,
        )

        self.assertEqual(
            result["platform_commission_kobo"],
            500_000,
        )

    def test_calculates_provider_net_amount(self):
        result = calculate_payment_amounts(
            service_amount_kobo=5_000_000,
        )

        self.assertEqual(
            result["provider_net_kobo"],
            4_500_000,
        )

    def test_commission_rounds_to_nearest_kobo(self):
        result = calculate_payment_amounts(
            service_amount_kobo=105,
        )

        self.assertEqual(
            result["platform_commission_kobo"],
            11,
        )

        self.assertEqual(
            result["provider_net_kobo"],
            94,
        )

    def test_rejects_zero_service_amount(self):
        with self.assertRaises(ValidationError):
            calculate_payment_amounts(
                service_amount_kobo=0,
            )

    def test_rejects_negative_service_amount(self):
        with self.assertRaises(ValidationError):
            calculate_payment_amounts(
                service_amount_kobo=-100,
            )

    def test_rejects_decimal_service_amount(self):
        with self.assertRaises(ValidationError):
            calculate_payment_amounts(
                service_amount_kobo=500.50,
            )

    def test_rejects_text_service_amount(self):
        with self.assertRaises(ValidationError):
            calculate_payment_amounts(
                service_amount_kobo="500000",
            )

    def test_rejects_boolean_service_amount(self):
        with self.assertRaises(ValidationError):
            calculate_payment_amounts(
                service_amount_kobo=True,
            )

    def test_returns_original_service_amount(self):
        result = calculate_payment_amounts(
            service_amount_kobo=5_000_000,
        )

        self.assertEqual(
            result["service_amount_kobo"],
            5_000_000,
        )
