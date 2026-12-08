
"""
Main URL configuration for GWANI POINT.
"""

from django.contrib import admin
from django.urls import include, path


urlpatterns = [
    path("admin/", admin.site.urls),

    path(
        "api/auth/",
        include("accounts.urls"),
    ),

    path(
        "api/catalog/",
        include("catalog.urls"),
    ),

    path(
        "api/providers/",
        include("providers.urls"),
    ),

    path(
        "api/bookings/",
        include("bookings.urls"),
    ),

    path(
        "api/payments/",
        include("payments.urls"),
    ),
]
