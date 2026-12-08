
"""
Tests for GWANI POINT Flutterwave webhooks.
"""

from datetime import date, time
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.urls import reverse

from rest_framework.test import APIClient

from accounts.models import User
from bookings.models import Booking
from catalog.models import Service, ServiceCategory
from payments.models import Payment


WEBHOOK_SECRET = "gwani-point-test-webhook-secret"


@override_settings(FLUTTERWAVE_SECRET_HASH=WEBHOOK_SECRET)
class FlutterwaveWebhookTests(TestCase):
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

    def setUp(self):
        self.client = APIClient()
        self.webhook_url = reverse("payments:flutterwave-webhook")

    def create_booking(self):
        return Booking.objects.create(
            customer=self.customer,
            provider=self.provider,
            service=self.service,
            description="Generator needs repair.",
            scheduled_date=date(2027, 1, 15),
            scheduled_time=time(10, 0),
            service_address="Port Harcourt, Rivers State",
            agreed_price_kobo=5_000_000,
            status=Booking.Status.ACCEPTED,
        )

    def create_payment(self, *, status=Payment.Status.PENDING):
        booking = self.create_booking()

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
            status=status,
        )

    @staticmethod
    def successful_event(payment, *, transaction_id=123456):
        return {
            "event": "charge.completed",
            "data": {
                "id": transaction_id,
                "tx_ref": payment.transaction_reference,
                "status": "successful",
            },
        }

    def post_webhook(self, payload, *, signature=WEBHOOK_SECRET):
        headers = {}

        if signature is not None:
            headers["HTTP_VERIF_HASH"] = signature

        return self.client.post(
            self.webhook_url,
            data=payload,
            format="json",
            **headers,
        )

    def test_missing_signature_is_rejected(self):
        payment = self.create_payment()

        response = self.post_webhook(
            self.successful_event(payment),
            signature=None,
        )

        self.assertEqual(response.status_code, 401)

    def test_invalid_signature_is_rejected(self):
        payment = self.create_payment()

        response = self.post_webhook(
            self.successful_event(payment),
            signature="incorrect-secret",
        )

        self.assertEqual(response.status_code, 401)

    @override_settings(FLUTTERWAVE_SECRET_HASH="")
    def test_missing_webhook_secret_returns_service_unavailable(self):
        payment = self.create_payment()

        response = self.post_webhook(
            self.successful_event(payment),
        )

        self.assertEqual(response.status_code, 503)

    @patch("payments.views.verify_flutterwave_payment")
    def test_unrelated_event_is_ignored(self, mock_verify):
        payment = self.create_payment()

        response = self.post_webhook(
            {
                "event": "transfer.completed",
                "data": {
                    "id": 123456,
                    "tx_ref": payment.transaction_reference,
                    "status": "successful",
                },
            }
        )

        self.assertEqual(response.status_code, 200)
        mock_verify.assert_not_called()

    @patch("payments.views.verify_flutterwave_payment")
    def test_unsuccessful_payment_event_is_ignored(self, mock_verify):
        payment = self.create_payment()

        response = self.post_webhook(
            {
                "event": "charge.completed",
                "data": {
                    "id": 123456,
                    "tx_ref": payment.transaction_reference,
                    "status": "failed",
                },
            }
        )

        self.assertEqual(response.status_code, 200)
        mock_verify.assert_not_called()

    @patch("payments.views.verify_flutterwave_payment")
    def test_successful_event_calls_payment_verification(
        self,
        mock_verify,
    ):
        payment = self.create_payment()

        mock_verify.return_value = payment

        response = self.post_webhook(
            self.successful_event(payment),
        )

        self.assertEqual(response.status_code, 200)

        mock_verify.assert_called_once_with(
            payment=payment,
            transaction_id=123456,
        )

    @patch("payments.views.verify_flutterwave_payment")
    def test_unknown_payment_reference_returns_not_found(
        self,
        mock_verify,
    ):
        response = self.post_webhook(
            {
                "event": "charge.completed",
                "data": {
                    "id": 123456,
                    "tx_ref": "GP-UNKNOWN-REFERENCE",
                    "status": "successful",
                },
            }
        )

        self.assertEqual(response.status_code, 404)
        mock_verify.assert_not_called()

    @patch("payments.views.verify_flutterwave_payment")
    def test_invalid_transaction_id_is_rejected(
        self,
        mock_verify,
    ):
        payment = self.create_payment()

        invalid_ids = [
            None,
            0,
            -1,
            True,
            "abc",
            "",
        ]

        for transaction_id in invalid_ids:
            with self.subTest(transaction_id=transaction_id):
                response = self.post_webhook(
                    self.successful_event(
                        payment,
                        transaction_id=transaction_id,
                    )
                )

                self.assertEqual(response.status_code, 400)

        mock_verify.assert_not_called()

    @patch("payments.views.verify_flutterwave_payment")
    def test_missing_transaction_reference_is_rejected(
        self,
        mock_verify,
    ):
        response = self.post_webhook(
            {
                "event": "charge.completed",
                "data": {
                    "id": 123456,
                    "status": "successful",
                },
            }
        )

        self.assertEqual(response.status_code, 400)
        mock_verify.assert_not_called()

    @patch("payments.views.verify_flutterwave_payment")
    def test_invalid_event_data_is_rejected(
        self,
        mock_verify,
    ):
        response = self.post_webhook(
            {
                "event": "charge.completed",
                "data": None,
            }
        )

        self.assertEqual(response.status_code, 400)
        mock_verify.assert_not_called()

    @patch("payments.views.verify_flutterwave_payment")
    def test_non_dictionary_payload_is_rejected(
        self,
        mock_verify,
    ):
        response = self.client.post(
            self.webhook_url,
            data=["invalid", "payload"],
            format="json",
            HTTP_VERIF_HASH=WEBHOOK_SECRET,
        )

        self.assertEqual(response.status_code, 400)
        mock_verify.assert_not_called()
