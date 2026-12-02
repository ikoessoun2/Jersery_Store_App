
"""
Custom permission classes for controlling access to the
jersey store's API resources.
"""

from rest_framework.permissions import BasePermission

from .models import User


class IsAdministrator(BasePermission):
    """
    Restrict access to authenticated users with administrator privileges.

    Only users whose role is ADMINISTRATOR can access views protected
    by this permission class.
    """

    message = "You must be an administrator to perform this action."

    def has_permission(self, request, view):
        """
        Check whether the requesting user is an administrator.

        Args:
            request: The incoming HTTP request.
            view: The API view being accessed.

        Returns:
            bool: True if the user is an authenticated administrator.
        """
        return (
            request.user.is_authenticated
            and request.user.role == User.Role.ADMINISTRATOR
        )


class IsCustomer(BasePermission):
    """
    Restrict access to authenticated customers.

    This permission prevents administrators and unauthenticated users
    from accessing customer-only endpoints.
    """

    message = "You must be a customer to perform this action."

    def has_permission(self, request, view):
        """
        Check whether the requesting user is a customer.

        Args:
            request: The incoming HTTP request.
            view: The API view being accessed.

        Returns:
            bool: True if the user is an authenticated customer.
        """
        return (
            request.user.is_authenticated
            and request.user.role == User.Role.CUSTOMER
        )

class IsAdministratorOrReadOnly(BasePermission):
    """
    Allow read-only access to everyone and write access to administrators.

    Safe HTTP methods (GET, HEAD, OPTIONS) are publicly accessible.
    All other HTTP methods require an authenticated administrator.
    """

    message = "Only administrators can modify this resource."

    def has_permission(self, request, view):
        """
        Determine whether the user can access or modify the resource.

        Args:
            request: The incoming HTTP request.
            view: The API view being accessed.

        Returns:
            bool: True for safe requests or authenticated administrators.
        """

        # Allow public read access without requiring authentication.
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True

        # Restrict create, update and delete operations to administrators.
        return (
            request.user.is_authenticated
            and request.user.role == User.Role.ADMINISTRATOR
        )
