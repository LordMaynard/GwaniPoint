
"""
API views for GWANI POINT payments.
"""

import hmac

from django.conf import settings
from django.core.exceptions import ValidationError as DjangoValidationError

from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from payments.models import Payment
from payments.serializers import (
    PaymentCheckoutRequestSerializer,
    PaymentSerializer,
)
from payments.services.payment_initiation_service import (
    create_payment_attempt,
)
from payments.services.flutterwave_checkout_service import (
    create_flutterwave_checkout,
)
from payments.services.flutterwave_verification_service import (
    verify_flutterwave_payment,
)


def handle_payment_validation_error(exc):
    """
    Convert Django validation errors into DRF API errors.
    """

    if hasattr(exc, "message_dict"):
        raise ValidationError(exc.message_dict)

    raise ValidationError({"payment": exc.messages})


class CustomerPaymentInitiationView(APIView):
    """
    Allow a customer to initiate payment for an accepted booking.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, booking_id):
        serializer = PaymentCheckoutRequestSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        try:
            payment = create_payment_attempt(
                customer=request.user,
                booking_id=booking_id,
                payment_method=serializer.validated_data[
                    "payment_method"
                ],
            )
        except DjangoValidationError as exc:
            handle_payment_validation_error(exc)

        response_serializer = PaymentSerializer(payment)

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED,
        )


class CustomerFlutterwaveCheckoutView(APIView):
    """
    Create a Flutterwave checkout session for the customer's payment.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, payment_id):
        try:
            payment = Payment.objects.get(
                pk=payment_id,
                customer=request.user,
            )
        except Payment.DoesNotExist:
            raise ValidationError(
                "Payment not found or you are not authorized to access it."
            )

        try:
            payment = create_flutterwave_checkout(
                payment=payment,
            )
        except DjangoValidationError as exc:
            handle_payment_validation_error(exc)

        response_serializer = PaymentSerializer(payment)

        return Response(
            response_serializer.data,
            status=status.HTTP_200_OK,
        )


class FlutterwavePaymentCallbackView(APIView):
    """
    Receive Flutterwave's checkout redirect and verify the transaction.

    Callback parameters are not proof of payment. The transaction
    is independently verified with Flutterwave before its status
    is updated.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        transaction_id = request.query_params.get("transaction_id")
        transaction_reference = request.query_params.get("tx_ref")

        if not transaction_id or not transaction_reference:
            return Response(
                {
                    "detail": (
                        "The payment callback is missing transaction "
                        "information."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            payment = Payment.objects.get(
                transaction_reference=transaction_reference,
                gateway=Payment.Gateway.FLUTTERWAVE,
            )
        except Payment.DoesNotExist:
            return Response(
                {"detail": "Payment transaction not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            payment = verify_flutterwave_payment(
                payment=payment,
                transaction_id=transaction_id,
            )
        except DjangoValidationError as exc:
            handle_payment_validation_error(exc)

        return Response(
            {
                "detail": "Payment successfully verified.",
                "payment": PaymentSerializer(payment).data,
            },
            status=status.HTTP_200_OK,
        )


class FlutterwaveWebhookView(APIView):
    """
    Receive and securely verify Flutterwave payment notifications.

    Flutterwave v3 authenticates webhook requests using the
    verif-hash HTTP header.

    A successful payment notification is independently verified
    against Flutterwave before the local payment is updated.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        secret_hash = settings.FLUTTERWAVE_SECRET_HASH

        if not secret_hash:
            return Response(
                {"detail": "Webhook verification is not configured."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        received_hash = request.headers.get("verif-hash", "")

        if not received_hash or not hmac.compare_digest(
            received_hash,
            secret_hash,
        ):
            return Response(
                {"detail": "Invalid webhook signature."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        payload = request.data

        if not isinstance(payload, dict):
            return Response(
                {"detail": "Invalid webhook payload."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Ignore events that are not completed payment notifications.
        if payload.get("event") != "charge.completed":
            return Response(status=status.HTTP_200_OK)

        data = payload.get("data")

        if not isinstance(data, dict):
            return Response(
                {"detail": "Invalid payment event data."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Only successful notifications require transaction verification.
        if data.get("status") != "successful":
            return Response(status=status.HTTP_200_OK)

        transaction_id = data.get("id")
        transaction_reference = data.get("tx_ref")

        if (
            isinstance(transaction_id, bool)
            or not isinstance(transaction_id, (int, str))
            or not str(transaction_id).isdigit()
            or int(transaction_id) <= 0
            or not isinstance(transaction_reference, str)
            or not transaction_reference.strip()
        ):
            return Response(
                {"detail": "Invalid transaction information."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            payment = Payment.objects.get(
                transaction_reference=transaction_reference,
                gateway=Payment.Gateway.FLUTTERWAVE,
            )
        except Payment.DoesNotExist:
            return Response(
                {"detail": "Payment transaction not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            verify_flutterwave_payment(
                payment=payment,
                transaction_id=transaction_id,
            )
        except DjangoValidationError as exc:
            handle_payment_validation_error(exc)

        return Response(status=status.HTTP_200_OK)
