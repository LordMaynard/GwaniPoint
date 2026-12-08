
"""
Database models for the GWANI POINT service catalogue.

The catalogue is administrator-managed.
Providers select from approved services rather than
creating their own categories or catalogue services.
"""

from django.db import models


class ServiceCategory(models.Model):
    """Represents a category of services on GWANI POINT."""

    name = models.CharField(
        max_length=100,
        unique=True,
    )

    slug = models.SlugField(
        max_length=120,
        unique=True,
    )

    description = models.TextField(
        blank=True,
    )

    is_active = models.BooleanField(
        default=True,
    )

    display_order = models.PositiveIntegerField(
        default=0,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        verbose_name = "Service Category"
        verbose_name_plural = "Service Categories"

        ordering = [
            "display_order",
            "name",
        ]

        indexes = [
            models.Index(
                fields=["is_active", "display_order"],
                name="catalog_cat_active_order_idx",
            ),
        ]

    def __str__(self):
        return self.name


class Service(models.Model):
    """Represents an individual service within a category."""

    category = models.ForeignKey(
        ServiceCategory,
        on_delete=models.PROTECT,
        related_name="services",
    )

    name = models.CharField(
        max_length=150,
    )

    slug = models.SlugField(
        max_length=170,
        unique=True,
    )

    description = models.TextField()

    is_active = models.BooleanField(
        default=True,
    )

    is_featured = models.BooleanField(
        default=False,
    )

    display_order = models.PositiveIntegerField(
        default=0,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        verbose_name = "Service"
        verbose_name_plural = "Services"

        ordering = [
            "display_order",
            "name",
        ]

        indexes = [
            models.Index(
                fields=["category", "is_active"],
                name="catalog_srv_cat_active_idx",
            ),
            models.Index(
                fields=["is_active", "is_featured"],
                name="catalog_srv_act_feat_idx",
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.category.name})"
