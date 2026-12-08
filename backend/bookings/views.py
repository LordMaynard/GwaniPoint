
"""
API views for GWANI POINT bookings and cancellations.
"""

from django.core.exceptions import ValidationError as DjangoValidationError

from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from bookings.models import Booking
from bookings.serializers import (
    BookingSerializer,
    BookingAcceptanceSerializer,
    BookingCancellationRequestSerializer,
    BookingCancellationSerializer,
    BookingCancellationReviewSerializer,
)
from bookings.services.booking_service import (
    create_booking,
    accept_booking,
    reject_booking,
)
from bookings.services.booking_lifecycle_service import (
    start_booking,
    complete_booking,
)
from bookings.services.booking_cancellation_service import (
    request_booking_cancellation,
    review_booking_cancellation,
)


def handle_booking_validation_error(exc):
    """
    Convert Django validation errors into DRF API validation errors.
    """

    if hasattr(exc, "message_dict"):
        raise ValidationError(exc.message_dict)

    raise ValidationError({"booking": exc.messages})


class CustomerBookingListCreateView(generics.ListCreateAPIView):
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Booking.objects
            .filter(customer=self.request.user)
            .select_related("customer", "provider", "service")
        )

    def create(self, request, *args, **kwargs):
        if request.user.role != User.Role.CUSTOMER:
            raise ValidationError(
                "Only customer accounts can create bookings."
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated_data = serializer.validated_data

        try:
            booking = create_booking(
                customer=request.user,
                provider=validated_data["provider"],
                service=validated_data["service"],
                description=validated_data["description"],
                scheduled_date=validated_data["scheduled_date"],
                scheduled_time=validated_data["scheduled_time"],
                service_address=validated_data["service_address"],
                proposed_price_kobo=validated_data.get(
                    "proposed_price_kobo"
                ),
            )
        except DjangoValidationError as exc:
            handle_booking_validation_error(exc)

        response_serializer = self.get_serializer(booking)

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED,
        )


class CustomerBookingDetailView(generics.RetrieveAPIView):
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated]
    lookup_url_kwarg = "booking_id"

    def get_queryset(self):
        return (
            Booking.objects
            .filter(customer=self.request.user)
            .select_related("customer", "provider", "service")
        )


class ProviderBookingListView(generics.ListAPIView):
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if self.request.user.role != User.Role.PROVIDER:
            return Booking.objects.none()

        return (
            Booking.objects
            .filter(provider=self.request.user)
            .select_related("customer", "provider", "service")
        )


class ProviderBookingDetailView(generics.RetrieveAPIView):
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated]
    lookup_url_kwarg = "booking_id"

    def get_queryset(self):
        if self.request.user.role != User.Role.PROVIDER:
            return Booking.objects.none()

        return (
            Booking.objects
            .filter(provider=self.request.user)
            .select_related("customer", "provider", "service")
        )


class ProviderAcceptBookingView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, booking_id):
        if request.user.role != User.Role.PROVIDER:
            raise ValidationError(
                "Only provider accounts can accept bookings."
            )

        serializer = BookingAcceptanceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            booking = accept_booking(
                provider=request.user,
                booking_id=booking_id,
                agreed_price_kobo=serializer.validated_data.get(
                    "agreed_price_kobo"
                ),
            )
        except DjangoValidationError as exc:
            handle_booking_validation_error(exc)

        response_serializer = BookingSerializer(booking)

        return Response(
            response_serializer.data,
            status=status.HTTP_200_OK,
        )


class ProviderRejectBookingView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, booking_id):
        if request.user.role != User.Role.PROVIDER:
            raise ValidationError(
                "Only provider accounts can reject bookings."
            )

        reason = request.data.get("reason", "")

        try:
            booking = reject_booking(
                provider=request.user,
                booking_id=booking_id,
                reason=reason,
            )
        except DjangoValidationError as exc:
            handle_booking_validation_error(exc)

        serializer = BookingSerializer(booking)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )


class ProviderStartBookingView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, booking_id):
        try:
            booking = start_booking(
                provider=request.user,
                booking_id=booking_id,
            )
        except DjangoValidationError as exc:
            handle_booking_validation_error(exc)

        serializer = BookingSerializer(booking)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )


class ProviderCompleteBookingView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, booking_id):
        try:
            booking = complete_booking(
                provider=request.user,
                booking_id=booking_id,
            )
        except DjangoValidationError as exc:
            handle_booking_validation_error(exc)

        serializer = BookingSerializer(booking)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )


class CustomerBookingCancellationView(APIView):
    """
    Allow a customer to request cancellation of their own booking.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, booking_id):
        if request.user.role != User.Role.CUSTOMER:
            raise ValidationError(
                "Only customer accounts can request cancellation "
                "through this endpoint."
            )

        serializer = BookingCancellationRequestSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        try:
            cancellation = request_booking_cancellation(
                requester=request.user,
                booking_id=booking_id,
                reason=serializer.validated_data["reason"],
            )
        except DjangoValidationError as exc:
            handle_booking_validation_error(exc)

        response_serializer = BookingCancellationSerializer(cancellation)

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED,
        )


class ProviderBookingCancellationView(APIView):
    """
    Allow a provider to request cancellation of an assigned booking.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, booking_id):
        if request.user.role != User.Role.PROVIDER:
            raise ValidationError(
                "Only provider accounts can request cancellation "
                "through this endpoint."
            )

        serializer = BookingCancellationRequestSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        try:
            cancellation = request_booking_cancellation(
                requester=request.user,
                booking_id=booking_id,
                reason=serializer.validated_data["reason"],
            )
        except DjangoValidationError as exc:
            handle_booking_validation_error(exc)

        response_serializer = BookingCancellationSerializer(cancellation)

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED,
        )


class AdminBookingCancellationReviewView(APIView):
    """
    Allow staff administrators to approve or reject pending cancellations.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, cancellation_id):
        # The service also checks this permission.
        if not (request.user.is_staff or request.user.is_superuser):
            raise ValidationError(
                "Only administrators can review cancellation requests."
            )

        serializer = BookingCancellationReviewSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        try:
            cancellation = review_booking_cancellation(
                admin_user=request.user,
                cancellation_id=cancellation_id,
                decision=serializer.validated_data["decision"],
                review_note=serializer.validated_data.get(
                    "review_note",
                    "",
                ),
            )
        except DjangoValidationError as exc:
            handle_booking_validation_error(exc)

        response_serializer = BookingCancellationSerializer(cancellation)

        return Response(
            response_serializer.data,
            status=status.HTTP_200_OK,
        )
