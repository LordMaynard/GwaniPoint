
"""
Public API views for the GWANI POINT service catalogue.
"""

from django.db.models import Q
from django.shortcuts import get_object_or_404

from rest_framework import generics
from rest_framework.permissions import AllowAny

from catalog.models import Service, ServiceCategory
from catalog.serializers import (
    ServiceCategorySerializer,
    ServiceSerializer,
)


class ServiceCategoryListView(generics.ListAPIView):
    """Return all active service categories."""

    serializer_class = ServiceCategorySerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return (
            ServiceCategory.objects
            .filter(is_active=True)
            .prefetch_related("services")
            .order_by("display_order", "name")
        )


class ServiceCategoryDetailView(generics.RetrieveAPIView):
    """Return one active category and its active services."""

    serializer_class = ServiceCategorySerializer
    permission_classes = [AllowAny]
    lookup_field = "slug"

    def get_queryset(self):
        return (
            ServiceCategory.objects
            .filter(is_active=True)
            .prefetch_related("services")
        )


class ServiceListView(generics.ListAPIView):
    """Return active services with optional filtering and search."""

    serializer_class = ServiceSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        queryset = (
            Service.objects
            .filter(
                is_active=True,
                category__is_active=True,
            )
            .select_related("category")
        )

        category_slug = self.request.query_params.get("category")
        search_query = self.request.query_params.get("search")
        featured = self.request.query_params.get("featured")

        if category_slug:
            queryset = queryset.filter(
                category__slug=category_slug.strip()
            )

        if search_query:
            search_query = search_query.strip()

            if search_query:
                queryset = queryset.filter(
                    Q(name__icontains=search_query)
                    | Q(description__icontains=search_query)
                    | Q(category__name__icontains=search_query)
                )

        if featured is not None:
            featured_value = featured.strip().lower()

            if featured_value in ("true", "1"):
                queryset = queryset.filter(is_featured=True)

            elif featured_value in ("false", "0"):
                queryset = queryset.filter(is_featured=False)

        return queryset.order_by(
            "display_order",
            "name",
        )


class ServiceDetailView(generics.RetrieveAPIView):
    """Return one active service."""

    serializer_class = ServiceSerializer
    permission_classes = [AllowAny]
    lookup_field = "slug"

    def get_queryset(self):
        return (
            Service.objects
            .filter(
                is_active=True,
                category__is_active=True,
            )
            .select_related("category")
        )
