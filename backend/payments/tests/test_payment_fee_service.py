
"""
Tests for GWANI POINT payment fee quotation services.
"""

from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from payments.models import Payment
from payments.services.flutterwave_service import (
    FlutterwaveAPIError,
)
from payments.services.payment_fee_service import (
    quote_processing_fee,
)


class PaymentFeeServiceTests(SimpleTestCase):

    @patch(
        "payments.services.payment_fee_service.flutterwave_request"
    )
    def test_card_fee_is_quoted_successfully(self, mock_request):
        mock_request.return_value = {
            "status": "success",
            "data": {
                "charge_amount": 50_140,
                "fee": 140,
                "merchant_fee": 0,
                "flutterwave_fee": 140,
                "stamp_duty_fee": 0,
                "currency": "NGN",
            },
        }

        result = quote_processing_fee(
            service_amount_kobo=5_000_000,
            payment_method=Payment.PaymentMethod.CARD,
        )

        mock_request.assert_called_once_with(
            method="GET",
            endpoint="transactions/fee",
            params={
                "amount": 50_000,
                "currency": "NGN",
                "payment_type": "card",
            },
        )

        self.assertEqual(
            result["service_amount_kobo"],
            5_000_000,
        )
        self.assertEqual(
            result["processing_fee_kobo"],
            14_000,
        )
        self.assertEqual(
            result["charged_amount_kobo"],
            5_014_000,
        )
        self.assertEqual(result["currency"], "NGN")

    @patch(
        "payments.services.payment_fee_service.flutterwave_request"
    )
    def test_bank_transfer_fee_is_quoted_successfully(
        self,
        mock_request,
    ):
        mock_request.return_value = {
            "status": "success",
            "data": {
                "charge_amount": 50_100,
                "fee": 100,
                "merchant_fee": 0,
                "flutterwave_fee": 100,
                "stamp_duty_fee": 0,
                "currency": "NGN",
            },
        }

        result = quote_processing_fee(
            service_amount_kobo=5_000_000,
            payment_method=Payment.PaymentMethod.BANK_TRANSFER,
        )

        mock_request.assert_called_once_with(
            method="GET",
            endpoint="transactions/fee",
            params={
                "amount": 50_000,
                "currency": "NGN",
                "payment_type": "bank_transfer",
            },
        )

        self.assertEqual(
            result["processing_fee_kobo"],
            10_000,
        )
        self.assertEqual(
            result["charged_amount_kobo"],
            5_010_000,
        )

    @patch(
        "payments.services.payment_fee_service.flutterwave_request"
    )
    def test_invalid_amount_is_rejected(self, mock_request):
        with self.assertRaises(ValidationError):
            quote_processing_fee(
                service_amount_kobo=0,
                payment_method=Payment.PaymentMethod.CARD,
            )

        mock_request.assert_not_called()

    @patch(
        "payments.services.payment_fee_service.flutterwave_request"
    )
    def test_boolean_amount_is_rejected(self, mock_request):
        with self.assertRaises(ValidationError):
            quote_processing_fee(
                service_amount_kobo=True,
                payment_method=Payment.PaymentMethod.CARD,
            )

        mock_request.assert_not_called()

    @patch(
        "payments.services.payment_fee_service.flutterwave_request"
    )
    def test_fractional_naira_amount_is_rejected(
        self,
        mock_request,
    ):
        with self.assertRaises(ValidationError):
            quote_processing_fee(
                service_amount_kobo=5_000_050,
                payment_method=Payment.PaymentMethod.CARD,
            )

        mock_request.assert_not_called()

    @patch(
        "payments.services.payment_fee_service.flutterwave_request"
    )
    def test_unsupported_payment_method_is_rejected(
        self,
        mock_request,
    ):
        with self.assertRaises(ValidationError):
            quote_processing_fee(
                service_amount_kobo=5_000_000,
                payment_method="crypto",
            )

        mock_request.assert_not_called()

    @patch(
        "payments.services.payment_fee_service.flutterwave_request"
    )
    def test_invalid_gateway_response_is_rejected(
        self,
        mock_request,
    ):
        mock_request.return_value = {
            "status": "success",
            "data": None,
        }

        with self.assertRaises(FlutterwaveAPIError):
            quote_processing_fee(
                service_amount_kobo=5_000_000,
                payment_method=Payment.PaymentMethod.CARD,
            )

    @patch(
        "payments.services.payment_fee_service.flutterwave_request"
    )
    def test_wrong_gateway_currency_is_rejected(
        self,
        mock_request,
    ):
        mock_request.return_value = {
            "status": "success",
            "data": {
                "charge_amount": 50_140,
                "fee": 140,
                "currency": "USD",
            },
        }

        with self.assertRaises(FlutterwaveAPIError):
            quote_processing_fee(
                service_amount_kobo=5_000_000,
                payment_method=Payment.PaymentMethod.CARD,
            )

    @patch(
        "payments.services.payment_fee_service.flutterwave_request"
    )
    def test_invalid_fee_value_is_rejected(
        self,
        mock_request,
    ):
        mock_request.return_value = {
            "status": "success",
            "data": {
                "charge_amount": 50_140,
                "fee": -140,
                "currency": "NGN",
            },
        }

        with self.assertRaises(FlutterwaveAPIError):
            quote_processing_fee(
                service_amount_kobo=5_000_000,
                payment_method=Payment.PaymentMethod.CARD,
            )

    @patch(
        "payments.services.payment_fee_service.flutterwave_request"
    )
    def test_charge_amount_below_service_price_is_rejected(
        self,
        mock_request,
    ):
        mock_request.return_value = {
            "status": "success",
            "data": {
                "charge_amount": 49_900,
                "fee": 100,
                "currency": "NGN",
            },
        }

        with self.assertRaises(FlutterwaveAPIError):
            quote_processing_fee(
                service_amount_kobo=5_000_000,
                payment_method=Payment.PaymentMethod.CARD,
            )
