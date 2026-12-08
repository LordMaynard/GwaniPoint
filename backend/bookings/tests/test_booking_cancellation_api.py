
"""
API tests for the GWANI POINT booking cancellation endpoints.
"""

from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from bookings.models import Booking, BookingCancellation
from catalog.models import Service, ServiceCategory


class BookingCancellationAPITests(APITestCase):
    """
    Test customer/provider cancellation requests and admin review.
    """

    def setUp(self):
        self.customer = User.objects.create_user(
            email="customer@example.com",
            password="TestPassword123!",
            role=User.Role.CUSTOMER,
        )

        self.other_customer = User.objects.create_user(
            email="othercustomer@example.com",
            password="TestPassword123!",
            role=User.Role.CUSTOMER,
        )

        self.provider = User.objects.create_user(
            email="provider@example.com",
            password="TestPassword123!",
            role=User.Role.PROVIDER,
        )

        self.other_provider = User.objects.create_user(
            email="otherprovider@example.com",
            password="TestPassword123!",
            role=User.Role.PROVIDER,
        )

        self.admin = User.objects.create_user(
            email="admin@example.com",
            password="TestPassword123!",
            role=User.Role.CUSTOMER,
            is_staff=True,
        )

        self.category = ServiceCategory.objects.create(
            name="Plumbing",
            slug="plumbing",
            description="Plumbing services.",
        )

        self.service = Service.objects.create(
            category=self.category,
            name="Pipe Repair",
            slug="pipe-repair",
            description="Professional pipe repair services.",
            is_active=True,
        )

        self.booking = Booking.objects.create(
            customer=self.customer,
            provider=self.provider,
            service=self.service,
            description="Repair a leaking kitchen pipe.",
            scheduled_date=timezone.localdate() + timedelta(days=2),
            scheduled_time="10:00",
            service_address="Port Harcourt, Rivers State",
            agreed_price_kobo=500000,
            status=Booking.Status.ACCEPTED,
        )

        self.customer_cancel_url = reverse(
            "bookings:customer-booking-cancel",
            kwargs={"booking_id": self.booking.pk},
        )

        self.provider_cancel_url = reverse(
            "bookings:provider-booking-cancel",
            kwargs={"booking_id": self.booking.pk},
        )

        self.client.force_authenticate(user=self.customer)

    def request_in_progress_cancellation(self):
        """
        Create an in-progress cancellation request through the API.
        """

        self.booking.status = Booking.Status.IN_PROGRESS
        self.booking.save(update_fields=["status"])

        self.client.force_authenticate(user=self.customer)

        return self.client.post(
            self.customer_cancel_url,
            {"reason": "The work cannot continue as agreed."},
            format="json",
        )

    def test_customer_can_cancel_accepted_booking(self):
        response = self.client.post(
            self.customer_cancel_url,
            {"reason": "I no longer need this service."},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.CANCELLED,
        )

        self.assertEqual(
            response.data["status"],
            BookingCancellation.Status.APPROVED,
        )

        self.assertEqual(
            response.data["reason"],
            "I no longer need this service.",
        )

        self.assertTrue(
            BookingCancellation.objects.filter(
                booking=self.booking,
                requested_by=self.customer,
            ).exists()
        )

    def test_customer_can_cancel_pending_booking(self):
        self.booking.status = Booking.Status.PENDING
        self.booking.save(update_fields=["status"])

        response = self.client.post(
            self.customer_cancel_url,
            {"reason": "My schedule has changed."},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.CANCELLED,
        )

    def test_provider_can_cancel_assigned_accepted_booking(self):
        self.client.force_authenticate(user=self.provider)

        response = self.client.post(
            self.provider_cancel_url,
            {"reason": "I am unable to complete this booking."},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.CANCELLED,
        )

        self.assertEqual(
            response.data["requested_by"],
            self.provider.pk,
        )

    def test_in_progress_cancellation_requires_admin_review(self):
        response = self.request_in_progress_cancellation()

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.DISPUTED,
        )

        self.assertEqual(
            response.data["status"],
            BookingCancellation.Status.PENDING_REVIEW,
        )

    def test_admin_can_approve_in_progress_cancellation(self):
        request_response = self.request_in_progress_cancellation()

        self.assertEqual(
            request_response.status_code,
            status.HTTP_201_CREATED,
        )

        cancellation_id = request_response.data["id"]

        review_url = reverse(
            "bookings:admin-booking-cancellation-review",
            kwargs={"cancellation_id": cancellation_id},
        )

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            review_url,
            {
                "decision": "approve",
                "review_note": "Cancellation approved after review.",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.booking.refresh_from_db()

        cancellation = BookingCancellation.objects.get(
            pk=cancellation_id
        )

        self.assertEqual(
            self.booking.status,
            Booking.Status.CANCELLED,
        )

        self.assertEqual(
            cancellation.status,
            BookingCancellation.Status.APPROVED,
        )

        self.assertEqual(
            cancellation.reviewed_by,
            self.admin,
        )

        self.assertEqual(
            response.data["review_note"],
            "Cancellation approved after review.",
        )

    def test_admin_can_reject_in_progress_cancellation(self):
        request_response = self.request_in_progress_cancellation()

        self.assertEqual(
            request_response.status_code,
            status.HTTP_201_CREATED,
        )

        cancellation_id = request_response.data["id"]

        review_url = reverse(
            "bookings:admin-booking-cancellation-review",
            kwargs={"cancellation_id": cancellation_id},
        )

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            review_url,
            {
                "decision": "reject",
                "review_note": "The cancellation request was rejected.",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.booking.refresh_from_db()

        cancellation = BookingCancellation.objects.get(
            pk=cancellation_id
        )

        self.assertEqual(
            self.booking.status,
            Booking.Status.IN_PROGRESS,
        )

        self.assertEqual(
            cancellation.status,
            BookingCancellation.Status.REJECTED,
        )

        self.assertEqual(
            cancellation.reviewed_by,
            self.admin,
        )

    def test_another_customer_cannot_cancel_booking(self):
        self.client.force_authenticate(user=self.other_customer)

        response = self.client.post(
            self.customer_cancel_url,
            {"reason": "Attempted unauthorized cancellation."},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.ACCEPTED,
        )

    def test_another_provider_cannot_cancel_booking(self):
        self.client.force_authenticate(user=self.other_provider)

        response = self.client.post(
            self.provider_cancel_url,
            {"reason": "Attempted unauthorized cancellation."},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.ACCEPTED,
        )

    def test_provider_cannot_use_customer_cancellation_endpoint(self):
        self.client.force_authenticate(user=self.provider)

        response = self.client.post(
            self.customer_cancel_url,
            {"reason": "Wrong endpoint."},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.ACCEPTED,
        )

    def test_customer_cannot_use_provider_cancellation_endpoint(self):
        response = self.client.post(
            self.provider_cancel_url,
            {"reason": "Wrong endpoint."},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.ACCEPTED,
        )

    def test_cancellation_requires_a_reason(self):
        response = self.client.post(
            self.customer_cancel_url,
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.ACCEPTED,
        )

    def test_cancellation_rejects_blank_reason(self):
        response = self.client.post(
            self.customer_cancel_url,
            {"reason": "   "},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.ACCEPTED,
        )

    def test_completed_booking_cannot_be_cancelled(self):
        self.booking.status = Booking.Status.COMPLETED
        self.booking.save(update_fields=["status"])

        response = self.client.post(
            self.customer_cancel_url,
            {"reason": "I want to cancel this completed booking."},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.COMPLETED,
        )

    def test_duplicate_pending_cancellation_request_is_rejected(self):
        first_response = self.request_in_progress_cancellation()

        self.assertEqual(
            first_response.status_code,
            status.HTTP_201_CREATED,
        )

        second_response = self.client.post(
            self.customer_cancel_url,
            {"reason": "Submitting another cancellation request."},
            format="json",
        )

        self.assertEqual(
            second_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(
            BookingCancellation.objects.filter(
                booking=self.booking,
                status=BookingCancellation.Status.PENDING_REVIEW,
            ).count(),
            1,
        )

    def test_non_admin_cannot_review_cancellation(self):
        request_response = self.request_in_progress_cancellation()

        self.assertEqual(
            request_response.status_code,
            status.HTTP_201_CREATED,
        )

        review_url = reverse(
            "bookings:admin-booking-cancellation-review",
            kwargs={
                "cancellation_id": request_response.data["id"],
            },
        )

        self.client.force_authenticate(user=self.customer)

        response = self.client.post(
            review_url,
            {
                "decision": "approve",
                "review_note": "Unauthorized review attempt.",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.DISPUTED,
        )

    def test_unauthenticated_user_cannot_cancel_booking(self):
        self.client.force_authenticate(user=None)

        response = self.client.post(
            self.customer_cancel_url,
            {"reason": "Unauthenticated request."},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_unauthenticated_user_cannot_review_cancellation(self):
        request_response = self.request_in_progress_cancellation()

        self.assertEqual(
            request_response.status_code,
            status.HTTP_201_CREATED,
        )

        review_url = reverse(
            "bookings:admin-booking-cancellation-review",
            kwargs={
                "cancellation_id": request_response.data["id"],
            },
        )

        self.client.force_authenticate(user=None)

        response = self.client.post(
            review_url,
            {"decision": "approve"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
