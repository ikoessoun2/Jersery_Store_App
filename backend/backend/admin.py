"""Common operator views for records governed by application services."""

from django.contrib import admin


class ReadOnlyAdmin(admin.ModelAdmin):
    """Permit inspection without offering edits that bypass transactions or validation."""

    def has_add_permission(self, request):
        """Keep creation in the corresponding application service."""
        return False

    def has_change_permission(self, request, obj=None):
        """Present the object as view-only, including for superusers."""
        return False

    def has_delete_permission(self, request, obj=None):
        """Prevent direct deletes through the operator dashboard."""
        return False
