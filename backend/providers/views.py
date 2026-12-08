
"""
API views for GWANI POINT provider management and public discovery.
"""

from django.db.models import Q
from django.shortcuts import get_object_or_404

from rest_framework import generics, status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from providers.models import ProviderProfile, ProviderService
from providers.permissions import (
    IsApprovedProvider,
    IsProvider,
    IsProviderProfileOwner,
    IsProviderServiceOwner,
)
from providers.serializers import (
    ProviderProfileSerializer,
    ProviderServiceSerializer,
    ProviderServiceCreateSerializer,
    ProviderServiceUpdateSerializer,
    PublicProviderProfileSerializer,
    PublicProviderDetailSerializer,
    PublicProviderServiceSerializer,
)
from providers.services.provider_service import (
    ProviderServiceError,
    create_provider_service,
    update_provider_service,
    deactivate_provider_service,
    reactivate_provider_service,
)


class ProviderDiscoveryPagination(PageNumberPagination):
    """
    Pagination for public provider discovery endpoints.
    """

    page_size = 12
    page_size_query_param = "page_size"
    max_page_size = 50


class PublicProviderQuerySetMixin:
    """
    Shared filtering rules for publicly discoverable providers.

    Only approved provider profiles are eligible for discovery.
    """

    def get_queryset(self):
        queryset = ProviderProfile.objects.filter(
            verification_status=(
                ProviderProfile.VerificationStatus.APPROVED
            ),
        ).select_related("user")

        params = self.request.query_params

        # By default, show providers who are available.
        available = params.get("available")

        if available is None:
            queryset = queryset.filter(is_available=True)

        elif available.lower() in ("true", "1", "yes"):
            queryset = queryset.filter(is_available=True)

        elif available.lower() in ("false", "0", "no"):
            queryset = queryset.filter(is_available=False)

        else:
            raise ValidationError({
                "available": (
                    "Use true or false for the availability filter."
                )
            })

        # Filter by city.
        city = params.get("city")

        if city:
            queryset = queryset.filter(
                city__iexact=city.strip()
            )

        # Filter by state.
        state = params.get("state")

        if state:
            queryset = queryset.filter(
                state__iexact=state.strip()
            )

        # Filter by service ID or service slug.
        service = params.get("service")

        if service:
            service_filter = Q(
                services__service__slug__iexact=service.strip()
            )

            if service.isdigit():
                service_filter |= Q(
                    services__service_id=int(service)
                )

            queryset = queryset.filter(
                service_filter,
                services__is_active=True,
                services__service__is_active=True,
            )

        # Filter by category ID or category slug.
        category = params.get("category")

        if category:
            category_filter = Q(
                services__service__category__slug__iexact=(
                    category.strip()
                )
            )

            if category.isdigit():
                category_filter |= Q(
                    services__service__category_id=int(category)
                )

            queryset = queryset.filter(
                category_filter,
                services__is_active=True,
                services__service__is_active=True,
            )

        # Filter by pricing type: fixed or quote.
        pricing_type = params.get("pricing_type")

        if pricing_type:
            if pricing_type not in ProviderService.PricingType.values:
                raise ValidationError({
                    "pricing_type": (
                        "Use either 'fixed' or 'quote'."
                    )
                })

            queryset = queryset.filter(
                services__pricing_type=pricing_type,
                services__is_active=True,
                services__service__is_active=True,
            )

        return queryset.distinct().order_by(
            "-created_at",
            "-id",
        )


class PublicProviderListView(
    PublicProviderQuerySetMixin,
    generics.ListAPIView,
):
    """
    Publicly browse approved providers.

    Supports city, state, service, category, availability
    and pricing-type filters.
    """

    permission_classes = [AllowAny]
    serializer_class = PublicProviderProfileSerializer
    pagination_class = ProviderDiscoveryPagination


class PublicProviderDetailView(generics.RetrieveAPIView):
    """
    Retrieve a publicly accessible provider profile and active services.

    Unapproved providers are treated as nonexistent.
    """

    permission_classes = [AllowAny]
    serializer_class = PublicProviderDetailSerializer
    lookup_url_kwarg = "provider_id"

    def get_queryset(self):
        return ProviderProfile.objects.filter(
            verification_status=(
                ProviderProfile.VerificationStatus.APPROVED
            ),
        ).select_related(
            "user",
        ).prefetch_related(
            "services__service",
            "services__service__category",
        )


class PublicProviderServiceListView(generics.ListAPIView):
    """
    List active service listings belonging to an approved provider.
    """

    permission_classes = [AllowAny]
    serializer_class = PublicProviderServiceSerializer
    pagination_class = ProviderDiscoveryPagination

    def get_queryset(self):
        provider = get_object_or_404(
            ProviderProfile.objects.filter(
                verification_status=(
                    ProviderProfile.VerificationStatus.APPROVED
                ),
            ),
            pk=self.kwargs["provider_id"],
        )

        queryset = (
            ProviderService.objects
            .filter(
                provider=provider,
                is_active=True,
                service__is_active=True,
            )
            .select_related(
                "service",
                "service__category",
            )
            .order_by(
                "service__display_order",
                "service__name",
            )
        )

        params = self.request.query_params

        pricing_type = params.get("pricing_type")

        if pricing_type:
            if pricing_type not in ProviderService.PricingType.values:
                raise ValidationError({
                    "pricing_type": (
                        "Use either 'fixed' or 'quote'."
                    )
                })

            queryset = queryset.filter(
                pricing_type=pricing_type
            )

        return queryset


class ProviderProfileView(APIView):
    """
    Retrieve and update the authenticated provider's profile.
    """

    permission_classes = [IsProviderProfileOwner]

    def get_object(self, request):
        try:
            profile = request.user.provider_profile
        except ProviderProfile.DoesNotExist:
            raise NotFound("Provider profile not found.")

        self.check_object_permissions(request, profile)

        return profile

    def get(self, request):
        profile = self.get_object(request)

        serializer = ProviderProfileSerializer(profile)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )

    def patch(self, request):
        profile = self.get_object(request)

        serializer = ProviderProfileSerializer(
            profile,
            data=request.data,
            partial=True,
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )


class ProviderServiceListCreateView(APIView):
    """
    List the authenticated provider's services or create a listing.
    """

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsApprovedProvider()]

        return [IsProvider()]

    def get(self, request):
        listings = (
            ProviderService.objects
            .filter(provider__user=request.user)
            .select_related(
                "provider",
                "service",
                "service__category",
            )
        )

        serializer = ProviderServiceSerializer(
            listings,
            many=True,
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = ProviderServiceCreateSerializer(
            data=request.data,
        )

        serializer.is_valid(raise_exception=True)

        validated_data = serializer.validated_data

        try:
            listing = create_provider_service(
                user=request.user,
                service_id=validated_data["service"].id,
                pricing_type=validated_data["pricing_type"],
                fixed_price_kobo=validated_data.get(
                    "fixed_price_kobo"
                ),
                description=validated_data.get(
                    "description",
                    "",
                ),
            )

        except ProviderServiceError as error:
            raise ValidationError({
                "detail": str(error),
            }) from error

        response_serializer = ProviderServiceSerializer(listing)

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED,
        )


class ProviderServiceDetailView(APIView):
    """
    Retrieve, update or deactivate one of the provider's listings.
    """

    def get_permissions(self):
        if self.request.method in ("PATCH", "DELETE"):
            return [
                IsApprovedProvider(),
                IsProviderServiceOwner(),
            ]

        return [IsProviderServiceOwner()]

    def get_object(self, request, listing_id):
        listing = get_object_or_404(
            ProviderService.objects.select_related(
                "provider",
                "provider__user",
                "service",
                "service__category",
            ),
            pk=listing_id,
            provider__user=request.user,
        )

        self.check_object_permissions(request, listing)

        return listing

    def get(self, request, listing_id):
        listing = self.get_object(request, listing_id)

        serializer = ProviderServiceSerializer(listing)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )

    def patch(self, request, listing_id):
        listing = self.get_object(request, listing_id)

        serializer = ProviderServiceUpdateSerializer(
            data=request.data,
            partial=True,
        )

        serializer.is_valid(raise_exception=True)

        try:
            updated_listing = update_provider_service(
                user=request.user,
                listing_id=listing.id,
                **serializer.validated_data,
            )

        except ProviderServiceError as error:
            raise ValidationError({
                "detail": str(error),
            }) from error

        response_serializer = ProviderServiceSerializer(
            updated_listing
        )

        return Response(
            response_serializer.data,
            status=status.HTTP_200_OK,
        )

    def delete(self, request, listing_id):
        listing = self.get_object(request, listing_id)

        try:
            deactivate_provider_service(
                user=request.user,
                listing_id=listing.id,
            )

        except ProviderServiceError as error:
            raise ValidationError({
                "detail": str(error),
            }) from error

        return Response(
            {
                "message": "Your service listing has been deactivated.",
            },
            status=status.HTTP_200_OK,
        )


class ProviderServiceReactivateView(APIView):
    """
    Reactivate a previously deactivated provider service listing.
    """

    permission_classes = [
        IsApprovedProvider,
        IsProviderServiceOwner,
    ]

    def post(self, request, listing_id):
        listing = get_object_or_404(
            ProviderService.objects.select_related(
                "provider",
                "provider__user",
                "service",
            ),
            pk=listing_id,
            provider__user=request.user,
        )

        self.check_object_permissions(request, listing)

        try:
            updated_listing = reactivate_provider_service(
                user=request.user,
                listing_id=listing.id,
            )

        except ProviderServiceError as error:
            raise ValidationError({
                "detail": str(error),
            }) from error

        serializer = ProviderServiceSerializer(updated_listing)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )
