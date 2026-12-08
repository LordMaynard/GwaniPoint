
"""
API view tests for GWANI POINT payments.
"""

from datetime import date, time
from unittest.mock import patch

from django.urls import reverse
from rest_framework.test import APITestCase

from accounts.models import User
from bookings.models import Booking
from catalog.models import Service, ServiceCategory
from payments.models import Payment


class PaymentAPIViewTests(APITestCase):
    """
    Test customer payment endpoints and Flutterwave callbacks.
    """

    @classmethod
    def setUpTestData(cls):
        cls.customer = User.objects.create_user(
            email="customer@example.com",
            password="StrongPassword123!",
            role=User.Role.CUSTOMER,
        )

        cls.other_customer = User.objects.create_user(
            email="othercustomer@example.com",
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

    def create_booking(
        self,
        *,
        customer=None,
        status=Booking.Status.ACCEPTED,
        agreed_price_kobo=5_000_000,
    ):
        return Booking.objects.create(
            customer=customer or self.customer,
            provider=self.provider,
            service=self.service,
            description="Generator needs repair.",
            scheduled_date=date(2027, 1, 15),
            scheduled_time=time(10, 0),
            service_address="Port Harcourt, Rivers State",
            agreed_price_kobo=agreed_price_kobo,
            status=status,
        )

    def create_payment(
        self,
        *,
        booking,
        customer=None,
        status=Payment.Status.CREATED,
    ):
        return Payment.objects.create(
            booking=booking,
            customer=customer or booking.customer,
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
    def fee_quote():
        return {
            "service_amount_kobo": 5_000_000,
            "processing_fee_kobo": 14_000,
            "charged_amount_kobo": 5_014_000,
            "currency": "NGN",
        }

    def test_authenticated_customer_can_initiate_payment(self):
        booking = self.create_booking()

        self.client.force_authenticate(user=self.customer)

        with patch(
            "payments.services.payment_initiation_service.quote_processing_fee"
        ) as mock_fee_quote:
            mock_fee_quote.return_value = self.fee_quote()

            response = self.client.post(
                reverse(
                    "payments:payment-initiate",
                    kwargs={"booking_id": booking.pk},
                ),
                {
                    "payment_method": Payment.PaymentMethod.CARD,
                },
                format="json",
            )

        self.assertEqual(response.status_code, 201)

        self.assertEqual(
            response.data["payment_method"],
            Payment.PaymentMethod.CARD,
        )

        self.assertEqual(
            response.data["service_amount_kobo"],
            5_000_000,
        )

        self.assertEqual(
            response.data["status"],
            Payment.Status.CREATED,
        )

        self.assertTrue(
            Payment.objects.filter(
                booking=booking,
                customer=self.customer,
            ).exists()
        )

    def test_customer_cannot_initiate_payment_for_another_customer(self):
        booking = self.create_booking(
            customer=self.other_customer,
        )

        self.client.force_authenticate(user=self.customer)

        with patch(
            "payments.services.payment_initiation_service.quote_processing_fee"
        ) as mock_fee_quote:
            mock_fee_quote.return_value = self.fee_quote()

            response = self.client.post(
                reverse(
                    "payments:payment-initiate",
                    kwargs={"booking_id": booking.pk},
                ),
                {
                    "payment_method": Payment.PaymentMethod.CARD,
                },
                format="json",
            )

        self.assertEqual(response.status_code, 400)

        self.assertFalse(
            Payment.objects.filter(booking=booking).exists()
        )

    def test_unauthenticated_user_cannot_initiate_payment(self):
        booking = self.create_booking()

        response = self.client.post(
            reverse(
                "payments:payment-initiate",
                kwargs={"booking_id": booking.pk},
            ),
            {
                "payment_method": Payment.PaymentMethod.CARD,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 401)

        self.assertFalse(
            Payment.objects.filter(booking=booking).exists()
        )

    @patch(
        "payments.views.create_flutterwave_checkout"
    )
    def test_customer_can_access_own_checkout(
        self,
        mock_create_checkout,
    ):
        booking = self.create_booking()

        payment = self.create_payment(
            booking=booking,
        )

        mock_create_checkout.return_value = payment

        self.client.force_authenticate(user=self.customer)

        response = self.client.post(
            reverse(
                "payments:payment-checkout",
                kwargs={"payment_id": payment.pk},
            ),
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["transaction_reference"],
            payment.transaction_reference,
        )

        mock_create_checkout.assert_called_once()

    @patch(
        "payments.views.create_flutterwave_checkout"
    )
    def test_customer_cannot_access_another_customers_checkout(
        self,
        mock_create_checkout,
    ):
        booking = self.create_booking(
            customer=self.other_customer,
        )

        payment = self.create_payment(
            booking=booking,
        )

        self.client.force_authenticate(user=self.customer)

        response = self.client.post(
            reverse(
                "payments:payment-checkout",
                kwargs={"payment_id": payment.pk},
            ),
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        mock_create_checkout.assert_not_called()

    @patch(
        "payments.views.create_flutterwave_checkout"
    )
    def test_unauthenticated_user_cannot_access_checkout(
        self,
        mock_create_checkout,
    ):
        booking = self.create_booking()

        payment = self.create_payment(
            booking=booking,
        )

        response = self.client.post(
            reverse(
                "payments:payment-checkout",
                kwargs={"payment_id": payment.pk},
            ),
            format="json",
        )

        self.assertEqual(response.status_code, 401)

        mock_create_checkout.assert_not_called()

    @patch(
        "payments.views.verify_flutterwave_payment"
    )
    def test_valid_callback_verifies_flutterwave_transaction(
        self,
        mock_verify,
    ):
        booking = self.create_booking()

        payment = self.create_payment(
            booking=booking,
            status=Payment.Status.PENDING,
        )

        mock_verify.return_value = payment

        response = self.client.get(
            reverse("payments:flutterwave-callback"),
            {
                "transaction_id": "123456789",
                "tx_ref": payment.transaction_reference,
                "status": "successful",
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["payment"]["transaction_reference"],
            payment.transaction_reference,
        )

        mock_verify.assert_called_once_with(
            payment=payment,
            transaction_id="123456789",
        )

    @patch(
        "payments.views.verify_flutterwave_payment"
    )
    def test_callback_verifies_transaction_independently_of_callback_status(
        self,
        mock_verify,
    ):
        booking = self.create_booking()

        payment = self.create_payment(
            booking=booking,
            status=Payment.Status.PENDING,
        )

        mock_verify.return_value = payment

        response = self.client.get(
            reverse("payments:flutterwave-callback"),
            {
                "transaction_id": "123456789",
                "tx_ref": payment.transaction_reference,
                "status": "failed",
            },
        )

        self.assertEqual(response.status_code, 200)

        mock_verify.assert_called_once_with(
            payment=payment,
            transaction_id="123456789",
        )

    @patch(
        "payments.views.verify_flutterwave_payment"
    )
    def test_callback_rejects_missing_transaction_information(
        self,
        mock_verify,
    ):
        response = self.client.get(
            reverse("payments:flutterwave-callback"),
            {
                "status": "successful",
            },
        )

        self.assertEqual(response.status_code, 400)

        mock_verify.assert_not_called()

    @patch(
        "payments.views.verify_flutterwave_payment"
    )
    def test_callback_rejects_unknown_transaction_reference(
        self,
        mock_verify,
    ):
        response = self.client.get(
            reverse("payments:flutterwave-callback"),
            {
                "transaction_id": "123456789",
                "tx_ref": "UNKNOWN-TRANSACTION-REFERENCE",
                "status": "successful",
            },
        )

        self.assertEqual(response.status_code, 404)

        mock_verify.assert_not_called()
