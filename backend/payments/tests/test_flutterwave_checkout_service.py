
"""
Tests for GWANI POINT Flutterwave hosted checkout services.
"""

from datetime import date, time, timedelta
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.utils import timezone

from accounts.models import User
from bookings.models import Booking
from catalog.models import Service, ServiceCategory
from payments.models import Payment
from payments.services.flutterwave_service import (
    FlutterwaveAPIError,
    FlutterwaveConfigurationError,
)
from payments.services.flutterwave_checkout_service import (
    create_flutterwave_checkout,
)


class FlutterwaveCheckoutServiceTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.customer = User.objects.create_user(
            email="customer@example.com",
            password="StrongPassword123!",
            first_name="Victor",
            last_name="Customer",
            role=User.Role.CUSTOMER,
            phone_number="08012345678",
        )

        cls.customer_without_phone = User.objects.create_user(
            email="customer2@example.com",
            password="StrongPassword123!",
            first_name="Another",
            last_name="Customer",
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

    def create_payment(
        self,
        *,
        booking=None,
        customer=None,
        payment_method=Payment.PaymentMethod.CARD,
        status=Payment.Status.CREATED,
        quoted_charge_amount_kobo=5_014_000,
        checkout_url="",
        expires_at=None,
    ):
        booking = booking or self.create_booking()
        customer = customer or booking.customer

        return Payment.objects.create(
            booking=booking,
            customer=customer,
            provider=booking.provider,
            payment_method=payment_method,
            service_amount_kobo=5_000_000,
            platform_commission_kobo=500_000,
            provider_net_kobo=4_500_000,
            processing_fee_kobo=14_000,
            quoted_charge_amount_kobo=quoted_charge_amount_kobo,
            currency="NGN",
            status=status,
            checkout_url=checkout_url,
            expires_at=expires_at,
        )

    @staticmethod
    def successful_checkout_response():
        return {
            "status": "success",
            "data": {
                "link": (
                    "https://checkout.flutterwave.com/"
                    "v3/hosted/pay/example-session"
                ),
            },
        }

    @override_settings(
        BACKEND_PUBLIC_URL="https://api.gwanipoint.com"
    )
    @patch(
        "payments.services.flutterwave_checkout_service.flutterwave_request"
    )
    def test_card_checkout_is_created_successfully(
        self,
        mock_request,
    ):
        mock_request.return_value = (
            self.successful_checkout_response()
        )

        payment = self.create_payment()

        result = create_flutterwave_checkout(
            payment=payment,
        )

        mock_request.assert_called_once()

        request_kwargs = mock_request.call_args.kwargs

        self.assertEqual(request_kwargs["method"], "POST")
        self.assertEqual(request_kwargs["endpoint"], "payments")

        payload = request_kwargs["payload"]

        self.assertEqual(
            payload["tx_ref"],
            payment.transaction_reference,
        )
        self.assertEqual(payload["amount"], 50_140)
        self.assertEqual(payload["currency"], "NGN")

        self.assertEqual(
            payload["redirect_url"],
            (
                "https://api.gwanipoint.com"
                "/api/payments/flutterwave/callback/"
            ),
        )

        self.assertEqual(payload["payment_options"], "card")

        self.assertEqual(
            payload["customer"]["email"],
            self.customer.email,
        )
        self.assertEqual(
            payload["customer"]["name"],
            "Victor Customer",
        )
        self.assertEqual(
            payload["customer"]["phone_number"],
            "08012345678",
        )

        self.assertEqual(
            payload["configuration"]["session_duration"],
            30,
        )

        self.assertEqual(
            result.status,
            Payment.Status.PENDING,
        )

        self.assertEqual(
            result.checkout_url,
            (
                "https://checkout.flutterwave.com/"
                "v3/hosted/pay/example-session"
            ),
        )

        self.assertIsNotNone(result.expires_at)

        result.refresh_from_db()

        self.assertEqual(
            result.status,
            Payment.Status.PENDING,
        )

        self.assertTrue(result.checkout_url)

        self.assertGreater(
            result.expires_at,
            timezone.now(),
        )

    @override_settings(
        BACKEND_PUBLIC_URL="https://api.gwanipoint.com"
    )
    @patch(
        "payments.services.flutterwave_checkout_service.flutterwave_request"
    )
    def test_bank_transfer_checkout_uses_flutterwave_option(
        self,
        mock_request,
    ):
        mock_request.return_value = (
            self.successful_checkout_response()
        )

        payment = self.create_payment(
            payment_method=Payment.PaymentMethod.BANK_TRANSFER,
        )

        create_flutterwave_checkout(
            payment=payment,
        )

        payload = mock_request.call_args.kwargs["payload"]

        self.assertEqual(
            payload["payment_options"],
            "banktransfer",
        )

    @override_settings(
        BACKEND_PUBLIC_URL="https://api.gwanipoint.com"
    )
    @patch(
        "payments.services.flutterwave_checkout_service.flutterwave_request"
    )
    def test_customer_phone_is_optional(
        self,
        mock_request,
    ):
        booking = self.create_booking()

        payment = self.create_payment(
            booking=booking,
            customer=self.customer_without_phone,
        )

        mock_request.return_value = (
            self.successful_checkout_response()
        )

        create_flutterwave_checkout(
            payment=payment,
        )

        customer_details = (
            mock_request.call_args.kwargs["payload"]["customer"]
        )

        self.assertEqual(
            customer_details["email"],
            self.customer_without_phone.email,
        )

        self.assertNotIn(
            "phone_number",
            customer_details,
        )

    @override_settings(
        BACKEND_PUBLIC_URL="https://api.gwanipoint.com"
    )
    @patch(
        "payments.services.flutterwave_checkout_service.flutterwave_request"
    )
    def test_existing_unexpired_checkout_link_is_reused(
        self,
        mock_request,
    ):
        existing_url = (
            "https://checkout.flutterwave.com/"
            "v3/hosted/pay/existing-session"
        )

        expiry = timezone.now() + timedelta(minutes=10)

        payment = self.create_payment(
            status=Payment.Status.PENDING,
            checkout_url=existing_url,
            expires_at=expiry,
        )

        result = create_flutterwave_checkout(
            payment=payment,
        )

        mock_request.assert_not_called()

        self.assertEqual(result.checkout_url, existing_url)
        self.assertEqual(result.status, Payment.Status.PENDING)

    @override_settings(
        BACKEND_PUBLIC_URL="https://api.gwanipoint.com"
    )
    @patch(
        "payments.services.flutterwave_checkout_service.flutterwave_request"
    )
    def test_expired_checkout_session_is_not_reused(
        self,
        mock_request,
    ):
        payment = self.create_payment(
            status=Payment.Status.PENDING,
            checkout_url=(
                "https://checkout.flutterwave.com/"
                "v3/hosted/pay/expired-session"
            ),
            expires_at=timezone.now() - timedelta(minutes=1),
        )

        with self.assertRaisesMessage(
            ValidationError,
            "This checkout session has expired.",
        ):
            create_flutterwave_checkout(
                payment=payment,
            )

        mock_request.assert_not_called()

        payment.refresh_from_db()

        self.assertEqual(
            payment.status,
            Payment.Status.PENDING,
        )

    @override_settings(
        BACKEND_PUBLIC_URL="https://api.gwanipoint.com"
    )
    @patch(
        "payments.services.flutterwave_checkout_service.flutterwave_request"
    )
    def test_pending_checkout_without_expiry_is_not_reused(
        self,
        mock_request,
    ):
        payment = self.create_payment(
            status=Payment.Status.PENDING,
            checkout_url=(
                "https://checkout.flutterwave.com/"
                "v3/hosted/pay/unknown-expiry"
            ),
            expires_at=None,
        )

        with self.assertRaisesMessage(
            ValidationError,
            "The checkout expiry is unknown.",
        ):
            create_flutterwave_checkout(
                payment=payment,
            )

        mock_request.assert_not_called()

    @override_settings(
        BACKEND_PUBLIC_URL="https://api.gwanipoint.com"
    )
    @patch(
        "payments.services.flutterwave_checkout_service.flutterwave_request"
    )
    def test_pending_payment_without_checkout_url_is_not_retried(
        self,
        mock_request,
    ):
        payment = self.create_payment(
            status=Payment.Status.PENDING,
            checkout_url="",
            expires_at=timezone.now() + timedelta(minutes=10),
        )

        with self.assertRaisesMessage(
            ValidationError,
            "This payment is awaiting confirmation.",
        ):
            create_flutterwave_checkout(
                payment=payment,
            )

        mock_request.assert_not_called()

    @override_settings(BACKEND_PUBLIC_URL="")
    @patch(
        "payments.services.flutterwave_checkout_service.flutterwave_request"
    )
    def test_missing_backend_public_url_is_rejected(
        self,
        mock_request,
    ):
        payment = self.create_payment()

        with self.assertRaises(
            FlutterwaveConfigurationError
        ):
            create_flutterwave_checkout(
                payment=payment,
            )

        mock_request.assert_not_called()

    @override_settings(
        BACKEND_PUBLIC_URL=(
            "https://your-public-backend-domain.com"
        )
    )
    @patch(
        "payments.services.flutterwave_checkout_service.flutterwave_request"
    )
    def test_placeholder_backend_url_is_rejected(
        self,
        mock_request,
    ):
        payment = self.create_payment()

        with self.assertRaises(
            FlutterwaveConfigurationError
        ):
            create_flutterwave_checkout(
                payment=payment,
            )

        mock_request.assert_not_called()

    @override_settings(
        BACKEND_PUBLIC_URL="http://api.gwanipoint.com"
    )
    @patch(
        "payments.services.flutterwave_checkout_service.flutterwave_request"
    )
    def test_non_https_backend_url_is_rejected(
        self,
        mock_request,
    ):
        payment = self.create_payment()

        with self.assertRaises(
            FlutterwaveConfigurationError
        ):
            create_flutterwave_checkout(
                payment=payment,
            )

        mock_request.assert_not_called()

    @override_settings(
        BACKEND_PUBLIC_URL="https://api.gwanipoint.com"
    )
    @patch(
        "payments.services.flutterwave_checkout_service.flutterwave_request"
    )
    def test_unaccepted_booking_cannot_start_checkout(
        self,
        mock_request,
    ):
        booking = self.create_booking()
        booking.status = Booking.Status.PENDING
        booking.save(update_fields=["status"])

        payment = self.create_payment(
            booking=booking,
        )

        with self.assertRaises(ValidationError):
            create_flutterwave_checkout(
                payment=payment,
            )

        mock_request.assert_not_called()

    @override_settings(
        BACKEND_PUBLIC_URL="https://api.gwanipoint.com"
    )
    @patch(
        "payments.services.flutterwave_checkout_service.flutterwave_request"
    )
    def test_changed_booking_price_is_rejected(
        self,
        mock_request,
    ):
        booking = self.create_booking()

        payment = self.create_payment(
            booking=booking,
        )

        booking.agreed_price_kobo = 6_000_000
        booking.save(update_fields=["agreed_price_kobo"])

        with self.assertRaises(ValidationError):
            create_flutterwave_checkout(
                payment=payment,
            )

        mock_request.assert_not_called()

    @override_settings(
        BACKEND_PUBLIC_URL="https://api.gwanipoint.com"
    )
    @patch(
        "payments.services.flutterwave_checkout_service.flutterwave_request"
    )
    def test_payment_without_quoted_amount_is_rejected(
        self,
        mock_request,
    ):
        payment = self.create_payment(
            quoted_charge_amount_kobo=None,
        )

        with self.assertRaises(ValidationError):
            create_flutterwave_checkout(
                payment=payment,
            )

        mock_request.assert_not_called()

    @override_settings(
        BACKEND_PUBLIC_URL="https://api.gwanipoint.com"
    )
    @patch(
        "payments.services.flutterwave_checkout_service.flutterwave_request"
    )
    def test_non_created_payment_without_checkout_is_rejected(
        self,
        mock_request,
    ):
        payment = self.create_payment(
            status=Payment.Status.FAILED,
        )

        with self.assertRaises(ValidationError):
            create_flutterwave_checkout(
                payment=payment,
            )

        mock_request.assert_not_called()

    @override_settings(
        BACKEND_PUBLIC_URL="https://api.gwanipoint.com"
    )
    @patch(
        "payments.services.flutterwave_checkout_service.flutterwave_request"
    )
    def test_invalid_gateway_checkout_response_is_rejected(
        self,
        mock_request,
    ):
        mock_request.return_value = {
            "status": "success",
            "data": None,
        }

        payment = self.create_payment()

        with self.assertRaises(FlutterwaveAPIError):
            create_flutterwave_checkout(
                payment=payment,
            )

        payment.refresh_from_db()

        self.assertEqual(
            payment.status,
            Payment.Status.CREATED,
        )

        self.assertFalse(payment.checkout_url)

    @override_settings(
        BACKEND_PUBLIC_URL="https://api.gwanipoint.com"
    )
    @patch(
        "payments.services.flutterwave_checkout_service.flutterwave_request"
    )
    def test_non_dictionary_gateway_response_is_rejected(
        self,
        mock_request,
    ):
        mock_request.return_value = None

        payment = self.create_payment()

        with self.assertRaises(FlutterwaveAPIError):
            create_flutterwave_checkout(
                payment=payment,
            )

        payment.refresh_from_db()

        self.assertEqual(
            payment.status,
            Payment.Status.CREATED,
        )

        self.assertFalse(payment.checkout_url)

    @override_settings(
        BACKEND_PUBLIC_URL="https://api.gwanipoint.com"
    )
    @patch(
        "payments.services.flutterwave_checkout_service.flutterwave_request"
    )
    def test_missing_checkout_link_is_rejected(
        self,
        mock_request,
    ):
        mock_request.return_value = {
            "status": "success",
            "data": {},
        }

        payment = self.create_payment()

        with self.assertRaises(FlutterwaveAPIError):
            create_flutterwave_checkout(
                payment=payment,
            )

        payment.refresh_from_db()

        self.assertEqual(
            payment.status,
            Payment.Status.CREATED,
        )

    @override_settings(
        BACKEND_PUBLIC_URL="https://api.gwanipoint.com"
    )
    @patch(
        "payments.services.flutterwave_checkout_service.flutterwave_request"
    )
    def test_untrusted_checkout_domain_is_rejected(
        self,
        mock_request,
    ):
        mock_request.return_value = {
            "status": "success",
            "data": {
                "link": "https://malicious.example.com/pay",
            },
        }

        payment = self.create_payment()

        with self.assertRaises(FlutterwaveAPIError):
            create_flutterwave_checkout(
                payment=payment,
            )

        payment.refresh_from_db()

        self.assertEqual(
            payment.status,
            Payment.Status.CREATED,
        )

        self.assertFalse(payment.checkout_url)

    @override_settings(
        BACKEND_PUBLIC_URL="https://api.gwanipoint.com"
    )
    @patch(
        "payments.services.flutterwave_checkout_service.flutterwave_request"
    )
    def test_checkout_url_with_untrusted_port_is_rejected(
        self,
        mock_request,
    ):
        mock_request.return_value = {
            "status": "success",
            "data": {
                "link": (
                    "https://checkout.flutterwave.com:8443/"
                    "v3/hosted/pay/example"
                ),
            },
        }

        payment = self.create_payment()

        with self.assertRaises(FlutterwaveAPIError):
            create_flutterwave_checkout(
                payment=payment,
            )

        payment.refresh_from_db()

        self.assertEqual(
            payment.status,
            Payment.Status.CREATED,
        )

        self.assertFalse(payment.checkout_url)

    @override_settings(
        BACKEND_PUBLIC_URL="https://api.gwanipoint.com"
    )
    @patch(
        "payments.services.flutterwave_checkout_service.flutterwave_request"
    )
    def test_gateway_error_does_not_mark_payment_as_failed(
        self,
        mock_request,
    ):
        mock_request.side_effect = FlutterwaveAPIError(
            "Flutterwave request timed out."
        )

        payment = self.create_payment()

        with self.assertRaises(FlutterwaveAPIError):
            create_flutterwave_checkout(
                payment=payment,
            )

        payment.refresh_from_db()

        self.assertEqual(
            payment.status,
            Payment.Status.CREATED,
        )

        self.assertFalse(payment.checkout_url)
