
"""
Business logic for managing GWANI POINT provider service listings.
"""

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction

from accounts.models import User
from catalog.models import Service
from providers.models import ProviderProfile, ProviderService


class ProviderServiceError(Exception):
    """Base exception for provider service operations."""


class ProviderNotEligibleError(ProviderServiceError):
    """Raised when a provider cannot manage service listings."""


class ProviderListingError(ProviderServiceError):
    """Raised when a provider listing operation is invalid."""


def validate_model_instance(instance):
    """
    Run Django model validation and translate errors into
    provider listing errors.
    """

    try:
        instance.full_clean()
    except DjangoValidationError as exc:
        raise ProviderListingError(
            "; ".join(exc.messages)
        ) from exc


def get_eligible_provider(user):
    """Return an approved provider profile."""

    if not user or not user.is_authenticated:
        raise ProviderNotEligibleError(
            "You must be authenticated to manage provider services."
        )

    if user.role != User.Role.PROVIDER:
        raise ProviderNotEligibleError(
            "Only provider accounts can manage provider services."
        )

    try:
        provider = ProviderProfile.objects.get(user=user)
    except ProviderProfile.DoesNotExist as exc:
        raise ProviderNotEligibleError(
            "Your provider profile has not been created."
        ) from exc

    if (
        provider.verification_status
        == ProviderProfile.VerificationStatus.SUSPENDED
    ):
        raise ProviderNotEligibleError(
            "Your provider account is suspended."
        )

    if (
        provider.verification_status
        != ProviderProfile.VerificationStatus.APPROVED
    ):
        raise ProviderNotEligibleError(
            "Your provider account must be approved before managing "
            "service listings."
        )

    return provider


def validate_provider_service(
    provider,
    service,
    pricing_type,
    fixed_price_kobo,
):
    """Validate provider eligibility, catalogue service and pricing."""

    if provider.user.role != User.Role.PROVIDER:
        raise ProviderListingError(
            "The associated account must have the provider role."
        )

    if (
        provider.verification_status
        != ProviderProfile.VerificationStatus.APPROVED
    ):
        raise ProviderNotEligibleError(
            "Only approved providers can manage service listings."
        )

    if not service.is_active:
        raise ProviderListingError(
            "This catalogue service is currently unavailable."
        )

    if pricing_type == ProviderService.PricingType.FIXED:
        if (
            fixed_price_kobo is None
            or isinstance(fixed_price_kobo, bool)
            or not isinstance(fixed_price_kobo, int)
            or fixed_price_kobo <= 0
        ):
            raise ProviderListingError(
                "A valid fixed price in kobo is required."
            )

    elif pricing_type == ProviderService.PricingType.QUOTE:
        if fixed_price_kobo is not None:
            raise ProviderListingError(
                "Quotation-based services cannot have a fixed price."
            )

    else:
        raise ProviderListingError("Invalid pricing type.")


@transaction.atomic
def create_provider_service(
    user,
    service_id,
    pricing_type,
    fixed_price_kobo=None,
    description="",
):
    """Create a service listing for an approved provider."""

    provider = get_eligible_provider(user)

    try:
        service = Service.objects.get(
            id=service_id,
            is_active=True,
        )
    except Service.DoesNotExist as exc:
        raise ProviderListingError(
            "The requested catalogue service does not exist or is inactive."
        ) from exc

    validate_provider_service(
        provider,
        service,
        pricing_type,
        fixed_price_kobo,
    )

    if ProviderService.objects.filter(
        provider=provider,
        service=service,
    ).exists():
        raise ProviderListingError(
            "You have already listed this service."
        )

    listing = ProviderService(
        provider=provider,
        service=service,
        pricing_type=pricing_type,
        fixed_price_kobo=fixed_price_kobo,
        description=description,
        is_active=True,
    )

    validate_model_instance(listing)

    try:
        listing.save()
    except IntegrityError as exc:
        raise ProviderListingError(
            "This service listing already exists or conflicts "
            "with an existing database record."
        ) from exc

    return listing


@transaction.atomic
def update_provider_service(
    user,
    listing_id,
    pricing_type=None,
    fixed_price_kobo=None,
    description=None,
):
    """Update a provider's existing service listing."""

    provider = get_eligible_provider(user)

    try:
        listing = ProviderService.objects.select_for_update().get(
            id=listing_id,
            provider=provider,
        )
    except ProviderService.DoesNotExist as exc:
        raise ProviderListingError(
            "The requested service listing was not found."
        ) from exc

    new_pricing_type = pricing_type or listing.pricing_type

    if pricing_type == ProviderService.PricingType.QUOTE:
        new_fixed_price = None
    elif pricing_type == ProviderService.PricingType.FIXED:
        new_fixed_price = fixed_price_kobo
    elif fixed_price_kobo is not None:
        new_fixed_price = fixed_price_kobo
    else:
        new_fixed_price = listing.fixed_price_kobo

    new_description = (
        listing.description
        if description is None
        else description
    )

    validate_provider_service(
        provider,
        listing.service,
        new_pricing_type,
        new_fixed_price,
    )

    listing.pricing_type = new_pricing_type
    listing.fixed_price_kobo = new_fixed_price
    listing.description = new_description

    validate_model_instance(listing)

    try:
        listing.save()
    except IntegrityError as exc:
        raise ProviderListingError(
            "The service listing could not be updated because "
            "of a database conflict."
        ) from exc

    return listing


@transaction.atomic
def deactivate_provider_service(user, listing_id):
    """Deactivate one of the provider's own listings."""

    provider = get_eligible_provider(user)

    try:
        listing = ProviderService.objects.select_for_update().get(
            id=listing_id,
            provider=provider,
        )
    except ProviderService.DoesNotExist as exc:
        raise ProviderListingError(
            "The requested service listing was not found."
        ) from exc

    if not listing.is_active:
        raise ProviderListingError(
            "This service listing is already inactive."
        )

    listing.is_active = False
    listing.save(update_fields=["is_active", "updated_at"])

    return listing


@transaction.atomic
def reactivate_provider_service(user, listing_id):
    """Reactivate an eligible provider's existing listing."""

    provider = get_eligible_provider(user)

    try:
        listing = ProviderService.objects.select_for_update().get(
            id=listing_id,
            provider=provider,
        )
    except ProviderService.DoesNotExist as exc:
        raise ProviderListingError(
            "The requested service listing was not found."
        ) from exc

    if listing.is_active:
        raise ProviderListingError(
            "This service listing is already active."
        )

    validate_provider_service(
        provider,
        listing.service,
        listing.pricing_type,
        listing.fixed_price_kobo,
    )

    listing.is_active = True
    validate_model_instance(listing)

    listing.save(update_fields=["is_active", "updated_at"])

    return listing
