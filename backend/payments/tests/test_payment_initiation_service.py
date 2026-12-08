
"""
Tests for GWANI POINT payment initiation services.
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
from payments.services.payment_initiation_service import (
    create_payment_attempt,
)


class PaymentInitiationServiceTests(TestCase):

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
        status=Payment.Status.PENDING,
        expires_at=None,
        payment_method=Payment.PaymentMethod.CARD,
    ):
        return Payment.objects.create(
            booking=booking,
            customer=booking.customer,
            provider=booking.provider,
            payment_method=payment_method,
            service_amount_kobo=5_000_000,
            platform_commission_kobo=500_000,
            provider_net_kobo=4_500_000,
            processing_fee_kobo=14_000,
            quoted_charge_amount_kobo=5_014_000,
            currency="NGN",
            status=status,
            expires_at=expires_at,
        )

    @staticmethod
    def fee_quote():
        """Return a representative Flutterwave fee quotation."""

        return {
            "service_amount_kobo": 5_000_000,
            "processing_fee_kobo": 14_000,
            "charged_amount_kobo": 5_014_000,
            "currency": "NGN",
        }

    @patch(
        "payments.services.payment_initiation_service.quote_processing_fee"
    )
    def test_customer_can_create_card_payment(self, mock_fee_quote):
        mock_fee_quote.return_value = self.fee_quote()
        booking = self.create_booking()

        payment = create_payment_attempt(
            customer=self.customer,
            booking_id=booking.pk,
            payment_method=Payment.PaymentMethod.CARD,
        )

        mock_fee_quote.assert_called_once_with(
            service_amount_kobo=5_000_000,
            payment_method=Payment.PaymentMethod.CARD,
        )

        self.assertEqual(payment.booking, booking)
        self.assertEqual(payment.customer, self.customer)
        self.assertEqual(payment.provider, self.provider)

        self.assertEqual(payment.service_amount_kobo, 5_000_000)
        self.assertEqual(payment.platform_commission_kobo, 500_000)
        self.assertEqual(payment.provider_net_kobo, 4_500_000)

        self.assertEqual(payment.processing_fee_kobo, 14_000)
        self.assertEqual(
            payment.quoted_charge_amount_kobo,
            5_014_000,
        )
        self.assertIsNone(payment.charged_amount_kobo)

        self.assertEqual(payment.currency, "NGN")
        self.assertEqual(payment.status, Payment.Status.CREATED)

        self.assertEqual(
            payment.payment_method,
            Payment.PaymentMethod.CARD,
        )

    @patch(
        "payments.services.payment_initiation_service.quote_processing_fee"
    )
    def test_customer_can_create_bank_transfer_payment(
        self,
        mock_fee_quote,
    ):
        mock_fee_quote.return_value = self.fee_quote()
        booking = self.create_booking()

        payment = create_payment_attempt(
            customer=self.customer,
            booking_id=booking.pk,
            payment_method=Payment.PaymentMethod.BANK_TRANSFER,
        )

        mock_fee_quote.assert_called_once_with(
            service_amount_kobo=5_000_000,
            payment_method=Payment.PaymentMethod.BANK_TRANSFER,
        )

        self.assertEqual(
            payment.payment_method,
            Payment.PaymentMethod.BANK_TRANSFER,
        )
        self.assertEqual(payment.processing_fee_kobo, 14_000)
        self.assertEqual(
            payment.quoted_charge_amount_kobo,
            5_014_000,
        )

    def test_unsupported_payment_method_is_rejected(self):
        booking = self.create_booking()

        with self.assertRaises(ValidationError):
            create_payment_attempt(
                customer=self.customer,
                booking_id=booking.pk,
                payment_method="crypto",
            )

    def test_provider_cannot_initiate_customer_payment(self):
        booking = self.create_booking()

        with self.assertRaises(ValidationError):
            create_payment_attempt(
                customer=self.provider,
                booking_id=booking.pk,
                payment_method=Payment.PaymentMethod.CARD,
            )

    def test_customer_cannot_pay_for_another_customers_booking(self):
        booking = self.create_booking(
            customer=self.other_customer,
        )

        with self.assertRaises(ValidationError):
            create_payment_attempt(
                customer=self.customer,
                booking_id=booking.pk,
                payment_method=Payment.PaymentMethod.CARD,
            )

    def test_pending_booking_cannot_be_paid(self):
        booking = self.create_booking(
            status=Booking.Status.PENDING,
        )

        with self.assertRaises(ValidationError):
            create_payment_attempt(
                customer=self.customer,
                booking_id=booking.pk,
                payment_method=Payment.PaymentMethod.CARD,
            )

    def test_booking_without_agreed_price_cannot_be_paid(self):
        booking = self.create_booking(
            agreed_price_kobo=None,
        )

        with self.assertRaises(ValidationError):
            create_payment_attempt(
                customer=self.customer,
                booking_id=booking.pk,
                payment_method=Payment.PaymentMethod.CARD,
            )

    @patch(
        "payments.services.payment_initiation_service.quote_processing_fee"
    )
    def test_second_active_payment_attempt_is_rejected(
        self,
        mock_fee_quote,
    ):
        mock_fee_quote.return_value = self.fee_quote()
        booking = self.create_booking()

        self.create_payment(
            booking=booking,
            status=Payment.Status.PENDING,
        )

        with self.assertRaises(ValidationError):
            create_payment_attempt(
                customer=self.customer,
                booking_id=booking.pk,
                payment_method=Payment.PaymentMethod.CARD,
            )

        mock_fee_quote.assert_not_called()

    @patch(
        "payments.services.payment_initiation_service.quote_processing_fee"
    )
    def test_successful_payment_prevents_another_attempt(
        self,
        mock_fee_quote,
    ):
        booking = self.create_booking()

        self.create_payment(
            booking=booking,
            status=Payment.Status.SUCCESSFUL,
        )

        with self.assertRaises(ValidationError):
            create_payment_attempt(
                customer=self.customer,
                booking_id=booking.pk,
                payment_method=Payment.PaymentMethod.CARD,
            )

        mock_fee_quote.assert_not_called()

    @patch(
        "payments.services.payment_initiation_service.quote_processing_fee"
    )
    def test_expired_payment_attempt_blocks_new_attempt(
        self,
        mock_fee_quote,
    ):
        booking = self.create_booking()

        self.create_payment(
            booking=booking,
            status=Payment.Status.EXPIRED,
        )

        with self.assertRaises(ValidationError):
            create_payment_attempt(
                customer=self.customer,
                booking_id=booking.pk,
                payment_method=Payment.PaymentMethod.CARD,
            )

        mock_fee_quote.assert_not_called()

    @patch(
        "payments.services.payment_initiation_service.quote_processing_fee"
    )
    def test_expired_pending_payment_blocks_new_attempt(
        self,
        mock_fee_quote,
    ):
        booking = self.create_booking()

        self.create_payment(
            booking=booking,
            status=Payment.Status.PENDING,
        )

        with self.assertRaises(ValidationError):
            create_payment_attempt(
                customer=self.customer,
                booking_id=booking.pk,
                payment_method=Payment.PaymentMethod.CARD,
            )

        mock_fee_quote.assert_not_called()

    @patch(
        "payments.services.payment_initiation_service.quote_processing_fee"
    )
    def test_created_payment_without_checkout_can_be_reused(
        self,
        mock_fee_quote,
    ):
        booking = self.create_booking()

        existing_payment = self.create_payment(
            booking=booking,
            status=Payment.Status.CREATED,
        )

        new_result = create_payment_attempt(
            customer=self.customer,
            booking_id=booking.pk,
            payment_method=Payment.PaymentMethod.CARD,
        )

        mock_fee_quote.assert_not_called()

        self.assertEqual(new_result.pk, existing_payment.pk)

        self.assertEqual(
            Payment.objects.filter(booking=booking).count(),
            1,
        )

    @patch(
        "payments.services.payment_initiation_service.quote_processing_fee"
    )
    def test_created_payment_with_different_method_is_not_reused(
        self,
        mock_fee_quote,
    ):
        booking = self.create_booking()

        self.create_payment(
            booking=booking,
            status=Payment.Status.CREATED,
            payment_method=Payment.PaymentMethod.CARD,
        )

        with self.assertRaises(ValidationError):
            create_payment_attempt(
                customer=self.customer,
                booking_id=booking.pk,
                payment_method=Payment.PaymentMethod.BANK_TRANSFER,
            )

        mock_fee_quote.assert_not_called()

    @patch(
        "payments.services.payment_initiation_service.quote_processing_fee"
    )
    def test_failed_payment_attempt_can_be_replaced(
        self,
        mock_fee_quote,
    ):
        mock_fee_quote.return_value = self.fee_quote()
        booking = self.create_booking()

        failed_payment = self.create_payment(
            booking=booking,
            status=Payment.Status.FAILED,
        )

        new_payment = create_payment_attempt(
            customer=self.customer,
            booking_id=booking.pk,
            payment_method=Payment.PaymentMethod.CARD,
        )

        self.assertEqual(
            failed_payment.status,
            Payment.Status.FAILED,
        )

        self.assertEqual(
            new_payment.status,
            Payment.Status.CREATED,
        )

        self.assertNotEqual(
            failed_payment.pk,
            new_payment.pk,
        )

    @patch(
        "payments.services.payment_initiation_service.quote_processing_fee"
    )
    def test_cancelled_payment_attempt_can_be_replaced(
        self,
        mock_fee_quote,
    ):
        mock_fee_quote.return_value = self.fee_quote()
        booking = self.create_booking()

        cancelled_payment = self.create_payment(
            booking=booking,
            status=Payment.Status.CANCELLED,
        )

        new_payment = create_payment_attempt(
            customer=self.customer,
            booking_id=booking.pk,
            payment_method=Payment.PaymentMethod.CARD,
        )

        self.assertEqual(
            cancelled_payment.status,
            Payment.Status.CANCELLED,
        )

        self.assertEqual(
            new_payment.status,
            Payment.Status.CREATED,
        )

        self.assertNotEqual(
            cancelled_payment.pk,
            new_payment.pk,
        )

    @patch(
        "payments.services.payment_initiation_service.quote_processing_fee"
    )
    def test_failed_fee_quote_does_not_create_payment(
        self,
        mock_fee_quote,
    ):
        mock_fee_quote.side_effect = FlutterwaveAPIError(
            "Flutterwave fee quotation failed."
        )

        booking = self.create_booking()

        with self.assertRaises(FlutterwaveAPIError):
            create_payment_attempt(
                customer=self.customer,
                booking_id=booking.pk,
                payment_method=Payment.PaymentMethod.CARD,
            )

        self.assertEqual(
            Payment.objects.filter(booking=booking).count(),
            0,
        )
