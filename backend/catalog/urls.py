
"""
URL routes for the GWANI POINT service catalogue.
"""

from django.urls import path

from catalog.views import (
    ServiceCategoryDetailView,
    ServiceCategoryListView,
    ServiceDetailView,
    ServiceListView,
)


app_name = "catalog"

urlpatterns = [
    path(
        "categories/",
        ServiceCategoryListView.as_view(),
        name="category-list",
    ),

    path(
        "categories/<slug:slug>/",
        ServiceCategoryDetailView.as_view(),
        name="category-detail",
    ),

    path(
        "services/",
        ServiceListView.as_view(),
        name="service-list",
    ),

    path(
        "services/<slug:slug>/",
        ServiceDetailView.as_view(),
        name="service-detail",
    ),
]
