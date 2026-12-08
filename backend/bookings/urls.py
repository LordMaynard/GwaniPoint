
"""
URL configuration for GWANI POINT bookings.
"""

from django.urls import path

from bookings.views import (
    CustomerBookingListCreateView,
    CustomerBookingDetailView,
    ProviderBookingListView,
    ProviderBookingDetailView,
    ProviderAcceptBookingView,
    ProviderRejectBookingView,
    ProviderStartBookingView,
    ProviderCompleteBookingView,
    CustomerBookingCancellationView,
    ProviderBookingCancellationView,
    AdminBookingCancellationReviewView,
)


app_name = "bookings"


urlpatterns = [
    # Customer booking endpoints.
    path(
        "",
        CustomerBookingListCreateView.as_view(),
        name="booking-list-create",
    ),
    path(
        "<int:booking_id>/",
        CustomerBookingDetailView.as_view(),
        name="booking-detail",
    ),

    # Customer cancellation.
    path(
        "<int:booking_id>/cancel/",
        CustomerBookingCancellationView.as_view(),
        name="customer-booking-cancel",
    ),

    # Provider booking endpoints.
    path(
        "provider/",
        ProviderBookingListView.as_view(),
        name="provider-booking-list",
    ),
    path(
        "provider/<int:booking_id>/",
        ProviderBookingDetailView.as_view(),
        name="provider-booking-detail",
    ),
    path(
        "provider/<int:booking_id>/accept/",
        ProviderAcceptBookingView.as_view(),
        name="provider-booking-accept",
    ),
    path(
        "provider/<int:booking_id>/reject/",
        ProviderRejectBookingView.as_view(),
        name="provider-booking-reject",
    ),
    path(
        "provider/<int:booking_id>/start/",
        ProviderStartBookingView.as_view(),
        name="provider-booking-start",
    ),
    path(
        "provider/<int:booking_id>/complete/",
        ProviderCompleteBookingView.as_view(),
        name="provider-booking-complete",
    ),

    # Provider cancellation.
    path(
        "provider/<int:booking_id>/cancel/",
        ProviderBookingCancellationView.as_view(),
        name="provider-booking-cancel",
    ),

    # Administrator cancellation review.
    path(
        "cancellations/<int:cancellation_id>/review/",
        AdminBookingCancellationReviewView.as_view(),
        name="admin-booking-cancellation-review",
    ),
]
