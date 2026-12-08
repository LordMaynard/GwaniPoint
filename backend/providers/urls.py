
"""
URL configuration for GWANI POINT provider APIs.
"""

from django.urls import path

from providers.views import (
    PublicProviderListView,
    PublicProviderDetailView,
    PublicProviderServiceListView,
    ProviderProfileView,
    ProviderServiceListCreateView,
    ProviderServiceDetailView,
    ProviderServiceReactivateView,
)


app_name = "providers"

urlpatterns = [
    # Public provider discovery
    path(
        "",
        PublicProviderListView.as_view(),
        name="public-provider-list",
    ),

    path(
        "<int:provider_id>/",
        PublicProviderDetailView.as_view(),
        name="public-provider-detail",
    ),

    path(
        "<int:provider_id>/services/",
        PublicProviderServiceListView.as_view(),
        name="public-provider-services",
    ),

    # Authenticated provider profile
    path(
        "me/",
        ProviderProfileView.as_view(),
        name="my-profile",
    ),

    # Authenticated provider service listings
    path(
        "me/services/",
        ProviderServiceListCreateView.as_view(),
        name="my-services",
    ),

    path(
        "me/services/<int:listing_id>/",
        ProviderServiceDetailView.as_view(),
        name="my-service-detail",
    ),

    path(
        "me/services/<int:listing_id>/reactivate/",
        ProviderServiceReactivateView.as_view(),
        name="reactivate-service",
    ),
]
