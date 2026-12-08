
"""
Tests for GWANI POINT Flutterwave payment verification.
"""

from datetime import date, time
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import TestCase

from accounts.models import User
from bookings.models import Booking
from catalog.models import Service, ServiceCategory
from payments.models import Payment
from payments.services.flutterwave_service import FlutterwaveAPIError
from payments.services.flutterwave_verification_service import (
    verify_flutterwave_payment,
)


class FlutterwaveVerificationServiceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.customer = User.objects.create_user(
            email="customer@example.com",
            password="StrongPassword123!",
            role=User.Role.CUSTOMER,
        )

        cls.provider = User.objects.create_user(
            email="provider@example.com",
            password="StrongPassword123!",
            role=User.Role.PROVIDER,
        )

        cls.category = ServiceCategory.objects.create(
            name="Repairs",
            slug="repairs",
        )

        cls.service = Service.objects.create(
            category=cls.category,
            name="Generator Repair",
            slug="generator-repair",
        )

    def create_booking(self, *, status=Booking.Status.ACCEPTED):
        return Booking.objects.create(
            customer=self.customer,
            provider=self.provider,
            service=self.service,
            description="Generator needs repair.",
            scheduled_date=date(2027, 1, 15),
            scheduled_time=time(10, 0),
            service_address="Port Harcourt, Rivers State",
            agreed_price_kobo=5_000_000,
            status=status,
        )

    def create_payment(
        self,
        *,
        booking=None,
        status=Payment.Status.PENDING,
        gateway_transaction_id=None,
    ):
        booking = booking or self.create_booking()

        return Payment.objects.create(
            booking=booking,
            customer=booking.customer,
            provider=booking.provider,
            gateway=Payment.Gateway.FLUTTERWAVE,
            payment_method=Payment.PaymentMethod.CARD,
            currency="NGN",
            service_amount_kobo=5_000_000,
            platform_commission_kobo=500_000,
            provider_net_kobo=4_500_000,
            processing_fee_kobo=14_000,
            quoted_charge_amount_kobo=5_014_000,
            gateway_transaction_id=gateway_transaction_id,
            status=status,
        )

    def successful_verification_response(
        self,
        payment,
        *,
        transaction_id=123456,
        amount=50140,
        charged_amount=50140,
        currency="NGN",
        transaction_status="successful",
        tx_ref=None,
    ):
        return {
            "status": "success",
            "data": {
                "id": transaction_id,
                "tx_ref": tx_ref or payment.transaction_reference,
                "flw_ref": "FLW-TEST-REFERENCE",
                "amount": amount,
                "charged_amount": charged_amount,
                "currency": currency,
                "status": transaction_status,
                "amount_settled": 49000,
            },
        }

    @patch(
        "payments.services.flutterwave_verification_service.flutterwave_request"
    )
    def test_successful_verification_updates_payment(self, mock_request):
        payment = self.create_payment()

        mock_request.return_value = self.successful_verification_response(
            payment
        )

        result = verify_flutterwave_payment(
            payment=payment,
            transaction_id=123456,
        )

        mock_request.assert_called_once_with(
            method="GET",
            endpoint="transactions/123456/verify",
        )

        result.refresh_from_db()

        self.assertEqual(result.status, Payment.Status.SUCCESSFUL)
        self.assertEqual(result.gateway_transaction_id, "123456")
        self.assertEqual(
            result.gateway_reference,
            "FLW-TEST-REFERENCE",
        )
        self.assertEqual(result.charged_amount_kobo, 5_014_000)
        self.assertIsNotNone(result.paid_at)

    @patch(
        "payments.services.flutterwave_verification_service.flutterwave_request"
    )
    def test_verification_can_use_transaction_reference(self, mock_request):
        payment = self.create_payment()

        mock_request.return_value = self.successful_verification_response(
            payment
        )

        result = verify_flutterwave_payment(payment=payment)

        mock_request.assert_called_once_with(
            method="GET",
            endpoint="transactions/verify_by_reference",
            params={"tx_ref": payment.transaction_reference},
        )

        result.refresh_from_db()

        self.assertEqual(result.status, Payment.Status.SUCCESSFUL)
        self.assertEqual(result.gateway_transaction_id, "123456")

    @patch(
        "payments.services.flutterwave_verification_service.flutterwave_request"
    )
    def test_expired_payment_can_be_verified_as_successful(
        self,
        mock_request,
    ):
        payment = self.create_payment(status=Payment.Status.EXPIRED)

        mock_request.return_value = self.successful_verification_response(
            payment
        )

        result = verify_flutterwave_payment(
            payment=payment,
            transaction_id=123456,
        )

        result.refresh_from_db()

        self.assertEqual(result.status, Payment.Status.SUCCESSFUL)
        self.assertEqual(result.gateway_transaction_id, "123456")
        self.assertIsNotNone(result.paid_at)

    @patch(
        "payments.services.flutterwave_verification_service.flutterwave_request"
    )
    def test_already_successful_payment_is_idempotent(self, mock_request):
        payment = self.create_payment(
            status=Payment.Status.SUCCESSFUL,
            gateway_transaction_id="123456",
        )

        result = verify_flutterwave_payment(
            payment=payment,
            transaction_id=123456,
        )

        mock_request.assert_not_called()
        self.assertEqual(result.status, Payment.Status.SUCCESSFUL)

    @patch(
        "payments.services.flutterwave_verification_service.flutterwave_request"
    )
    def test_successful_payment_rejects_different_transaction_id(
        self,
        mock_request,
    ):
        payment = self.create_payment(
            status=Payment.Status.SUCCESSFUL,
            gateway_transaction_id="123456",
        )

        with self.assertRaises(ValidationError):
            verify_flutterwave_payment(
                payment=payment,
                transaction_id=999999,
            )

        mock_request.assert_not_called()

    @patch(
        "payments.services.flutterwave_verification_service.flutterwave_request"
    )
    def test_rejects_mismatched_transaction_reference(self, mock_request):
        payment = self.create_payment()

        mock_request.return_value = self.successful_verification_response(
            payment,
            tx_ref="WRONG-REFERENCE",
        )

        with self.assertRaises(ValidationError):
            verify_flutterwave_payment(
                payment=payment,
                transaction_id=123456,
            )

        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PENDING)

    @patch(
        "payments.services.flutterwave_verification_service.flutterwave_request"
    )
    def test_rejects_wrong_currency(self, mock_request):
        payment = self.create_payment()

        mock_request.return_value = self.successful_verification_response(
            payment,
            currency="USD",
        )

        with self.assertRaises(ValidationError):
            verify_flutterwave_payment(
                payment=payment,
                transaction_id=123456,
            )

        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PENDING)

    @patch(
        "payments.services.flutterwave_verification_service.flutterwave_request"
    )
    def test_rejects_unsuccessful_gateway_transaction(self, mock_request):
        payment = self.create_payment()

        mock_request.return_value = self.successful_verification_response(
            payment,
            transaction_status="failed",
        )

        with self.assertRaises(ValidationError):
            verify_flutterwave_payment(
                payment=payment,
                transaction_id=123456,
            )

        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PENDING)

    @patch(
        "payments.services.flutterwave_verification_service.flutterwave_request"
    )
    def test_rejects_amount_below_quoted_amount(self, mock_request):
        payment = self.create_payment()

        mock_request.return_value = self.successful_verification_response(
            payment,
            amount=50139,
        )

        with self.assertRaises(ValidationError):
            verify_flutterwave_payment(
                payment=payment,
                transaction_id=123456,
            )

        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PENDING)

    @patch(
        "payments.services.flutterwave_verification_service.flutterwave_request"
    )
    def test_rejects_charged_amount_below_quoted_amount(self, mock_request):
        payment = self.create_payment()

        mock_request.return_value = self.successful_verification_response(
            payment,
            charged_amount=50139,
        )

        with self.assertRaises(ValidationError):
            verify_flutterwave_payment(
                payment=payment,
                transaction_id=123456,
            )

        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PENDING)

    @patch(
        "payments.services.flutterwave_verification_service.flutterwave_request"
    )
    def test_rejects_malformed_verification_response(self, mock_request):
        payment = self.create_payment()

        mock_request.return_value = {
            "status": "success",
            "data": None,
        }

        with self.assertRaises(FlutterwaveAPIError):
            verify_flutterwave_payment(
                payment=payment,
                transaction_id=123456,
            )

    @patch(
        "payments.services.flutterwave_verification_service.flutterwave_request"
    )
    def test_rejects_mismatched_gateway_transaction_id(self, mock_request):
        payment = self.create_payment()

        mock_request.return_value = self.successful_verification_response(
            payment,
            transaction_id=999999,
        )

        with self.assertRaises(FlutterwaveAPIError):
            verify_flutterwave_payment(
                payment=payment,
                transaction_id=123456,
            )

    def test_rejects_invalid_transaction_ids(self):
        payment = self.create_payment()

        invalid_ids = [0, -1, True, "abc"]

        for transaction_id in invalid_ids:
            with self.subTest(transaction_id=transaction_id):
                with patch(
                    "payments.services.flutterwave_verification_service."
                    "flutterwave_request"
                ) as mock_request:
                    with self.assertRaises(ValidationError):
                        verify_flutterwave_payment(
                            payment=payment,
                            transaction_id=transaction_id,
                        )

                    mock_request.assert_not_called()

    def test_rejects_payment_without_quoted_amount(self):
        payment = self.create_payment()
        payment.quoted_charge_amount_kobo = None
        payment.save(update_fields=["quoted_charge_amount_kobo"])

        with patch(
            "payments.services.flutterwave_verification_service."
            "flutterwave_request"
        ) as mock_request:
            with self.assertRaises(ValidationError):
                verify_flutterwave_payment(
                    payment=payment,
                    transaction_id=123456,
                )

            mock_request.assert_not_called()

    def test_rejects_payment_that_is_not_created_or_pending_or_expired(self):
        for status in [
            Payment.Status.FAILED,
            Payment.Status.CANCELLED,
        ]:
            with self.subTest(status=status):
                payment = self.create_payment(status=status)

                with patch(
                    "payments.services.flutterwave_verification_service."
                    "flutterwave_request"
                ) as mock_request:
                    with self.assertRaises(ValidationError):
                        verify_flutterwave_payment(
                            payment=payment,
                            transaction_id=123456,
                        )

                    mock_request.assert_not_called()

    @patch(
        "payments.services.flutterwave_verification_service.flutterwave_request"
    )
    def test_rejects_duplicate_gateway_transaction_id(self, mock_request):
        existing_payment = self.create_payment(
            status=Payment.Status.SUCCESSFUL,
            gateway_transaction_id="123456",
        )

        booking = self.create_booking()
        payment = self.create_payment(booking=booking)

        mock_request.return_value = self.successful_verification_response(
            payment
        )

        with self.assertRaises(ValidationError):
            verify_flutterwave_payment(
                payment=payment,
                transaction_id=123456,
            )

        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PENDING)
        self.assertEqual(
            existing_payment.gateway_transaction_id,
            "123456",
        )

    @patch(
        "payments.services.flutterwave_verification_service.flutterwave_request"
    )
    def test_rejects_second_successful_payment_for_same_booking(
        self,
        mock_request,
    ):
        booking = self.create_booking()

        self.create_payment(
            booking=booking,
            status=Payment.Status.SUCCESSFUL,
            gateway_transaction_id="111111",
        )

        payment = self.create_payment(
            booking=booking,
            status=Payment.Status.PENDING,
        )

        mock_request.return_value = self.successful_verification_response(
            payment
        )

        with self.assertRaises(ValidationError):
            verify_flutterwave_payment(
                payment=payment,
                transaction_id=123456,
            )

        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PENDING)
