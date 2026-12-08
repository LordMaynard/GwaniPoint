
"""
Database models for GWANI POINT provider management.
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models

from accounts.models import User


class ProviderProfile(models.Model):
    """
    Stores the professional and business profile of a provider.

    Each provider account can have only one provider profile.
    """

    class VerificationStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        UNDER_REVIEW = "under_review", "Under Review"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        SUSPENDED = "suspended", "Suspended"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="provider_profile",
        limit_choices_to={"role": User.Role.PROVIDER},
    )

    business_name = models.CharField(
        max_length=150,
        blank=True,
    )

    bio = models.TextField(
        max_length=2000,
        blank=True,
    )

    profile_photo = models.ImageField(
        upload_to="providers/profile_photos/",
        blank=True,
        null=True,
    )

    business_address = models.CharField(
        max_length=255,
        blank=True,
    )

    city = models.CharField(
        max_length=100,
        default="Port Harcourt",
    )

    state = models.CharField(
        max_length=100,
        default="Rivers State",
    )

    country = models.CharField(
        max_length=100,
        default="Nigeria",
    )

    years_of_experience = models.PositiveSmallIntegerField(
        default=0,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(60),
        ],
    )

    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
        db_index=True,
    )

    is_available = models.BooleanField(
        default=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        verbose_name = "Provider Profile"
        verbose_name_plural = "Provider Profiles"

        ordering = [
            "-created_at",
        ]

        indexes = [
            models.Index(
                fields=["city", "state"],
                name="providers_city_state_idx",
            ),
            models.Index(
                fields=["verification_status", "is_available"],
                name="providers_status_avail_idx",
            ),
        ]

    def __str__(self):
        return self.business_name or str(self.user.email)

    @property
    def is_verified(self):
        """Return whether an administrator has approved the provider."""

        return (
            self.verification_status
            == self.VerificationStatus.APPROVED
        )


class ProviderVerification(models.Model):
    """
    Stores private identity and professional verification documents.

    Verification files must never be exposed through public media URLs.
    Access will be provided through an authorized administrator endpoint.
    """

    class DocumentType(models.TextChoices):
        GOVERNMENT_ID = "government_id", "Government-issued ID"

        PROFESSIONAL_CERTIFICATE = (
            "professional_certificate",
            "Professional Certificate",
        )

        BUSINESS_REGISTRATION = (
            "business_registration",
            "Business Registration",
        )

        ADDRESS_PROOF = "address_proof", "Proof of Address"

        OTHER = "other", "Other Supporting Document"

    class ReviewStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    provider = models.ForeignKey(
        ProviderProfile,
        on_delete=models.CASCADE,
        related_name="verification_documents",
    )

    document_type = models.CharField(
        max_length=30,
        choices=DocumentType.choices,
    )

    document_file = models.FileField(
        upload_to="private/provider_verification/",
        max_length=255,
    )

    review_status = models.CharField(
        max_length=20,
        choices=ReviewStatus.choices,
        default=ReviewStatus.PENDING,
        db_index=True,
    )

    review_notes = models.TextField(
        max_length=1000,
        blank=True,
    )

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_provider_documents",
    )

    submitted_at = models.DateTimeField(
        auto_now_add=True,
    )

    reviewed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = "Provider Verification Document"
        verbose_name_plural = "Provider Verification Documents"

        ordering = [
            "-submitted_at",
        ]

        indexes = [
            models.Index(
                fields=["provider", "review_status"],
                name="provider_doc_status_idx",
            ),
        ]

    def __str__(self):
        return (
            f"{self.get_document_type_display()} - "
            f"{self.provider}"
        )


class ProviderService(models.Model):
    """
    Connects a provider to a service in the main catalogue.

    Each provider can list a catalogue service only once.
    """

    class PricingType(models.TextChoices):
        FIXED = "fixed", "Fixed Price"
        QUOTE = "quote", "Request a Quotation"

    provider = models.ForeignKey(
        ProviderProfile,
        on_delete=models.CASCADE,
        related_name="services",
    )

    service = models.ForeignKey(
        "catalog.Service",
        on_delete=models.PROTECT,
        related_name="provider_listings",
    )

    pricing_type = models.CharField(
        max_length=10,
        choices=PricingType.choices,
        default=PricingType.QUOTE,
    )

    fixed_price_kobo = models.PositiveBigIntegerField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(1),
        ],
        help_text=(
            "Required for fixed-price services. "
            "Store the amount in Nigerian kobo."
        ),
    )

    description = models.TextField(
        max_length=2000,
        blank=True,
        help_text=(
            "Describe how the provider delivers this service."
        ),
    )

    is_active = models.BooleanField(
        default=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        verbose_name = "Provider Service"
        verbose_name_plural = "Provider Services"

        ordering = [
            "-created_at",
        ]

        constraints = [
            models.UniqueConstraint(
                fields=["provider", "service"],
                name="unique_provider_catalog_service",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        pricing_type="fixed",
                        fixed_price_kobo__isnull=False,
                    )
                    | models.Q(
                        pricing_type="quote",
                        fixed_price_kobo__isnull=True,
                    )
                ),
                name="provider_service_valid_pricing",
            ),
        ]

        indexes = [
            models.Index(
                fields=["service", "is_active"],
                name="provider_service_active_idx",
            ),
            models.Index(
                fields=["provider", "is_active"],
                name="provider_listing_active_idx",
            ),
        ]

    def clean(self):
        """Validate provider service pricing and ownership."""

        super().clean()

        if (
            self.provider_id
            and self.provider.user.role != User.Role.PROVIDER
        ):
            raise ValidationError({
                "provider": "The account must have the provider role."
            })

        if self.pricing_type == self.PricingType.FIXED:
            if self.fixed_price_kobo is None:
                raise ValidationError({
                    "fixed_price_kobo": (
                        "A fixed price is required for fixed-price services."
                    )
                })

            if self.fixed_price_kobo <= 0:
                raise ValidationError({
                    "fixed_price_kobo": (
                        "The fixed price must be greater than zero."
                    )
                })

        elif self.pricing_type == self.PricingType.QUOTE:
            if self.fixed_price_kobo is not None:
                raise ValidationError({
                    "fixed_price_kobo": (
                        "Quotation-based services must not have "
                        "a fixed price."
                    )
                })

        if (
            self.provider_id
            and self.service_id
            and not self.service.is_active
        ):
            raise ValidationError({
                "service": "This catalogue service is inactive."
            })

    def __str__(self):
        return (
            f"{self.provider} - {self.service.name}"
        )
