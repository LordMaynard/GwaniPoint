
"""
Custom permissions for GWANI POINT provider endpoints.
"""

from accounts.models import User
from rest_framework.permissions import BasePermission

from providers.models import ProviderProfile


class IsProvider(BasePermission):
    """
    Allow authenticated users with the provider role.
    """

    message = "Only provider accounts can access this resource."

    def has_permission(self, request, view):
        user = request.user

        return (
            user
            and user.is_authenticated
            and user.role == User.Role.PROVIDER
        )


class IsApprovedProvider(BasePermission):
    """
    Allow only authenticated, approved provider accounts.
    """

    message = (
        "Your provider account must be approved before "
        "you can perform this action."
    )

    def has_permission(self, request, view):
        user = request.user

        if not user or not user.is_authenticated:
            return False

        if user.role != User.Role.PROVIDER:
            return False

        try:
            provider = user.provider_profile
        except ProviderProfile.DoesNotExist:
            return False

        return (
            provider.verification_status
            == ProviderProfile.VerificationStatus.APPROVED
        )


class IsProviderProfileOwner(BasePermission):
    """
    Allow a provider to access only their own profile.
    """

    message = "You can only access your own provider profile."

    def has_permission(self, request, view):
        user = request.user

        return (
            user
            and user.is_authenticated
            and user.role == User.Role.PROVIDER
        )

    def has_object_permission(self, request, view, obj):
        return (
            request.user.role == User.Role.PROVIDER
            and obj.user_id == request.user.id
        )


class IsProviderServiceOwner(BasePermission):
    """
    Allow a provider to access only their own service listings.
    """

    message = "You can only manage your own service listings."

    def has_permission(self, request, view):
        user = request.user

        return (
            user
            and user.is_authenticated
            and user.role == User.Role.PROVIDER
        )

    def has_object_permission(self, request, view, obj):
        return (
            request.user.role == User.Role.PROVIDER
            and obj.provider.user_id == request.user.id
        )
