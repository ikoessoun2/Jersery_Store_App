"""Manage email-based user accounts through Django's password-aware admin."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth.forms import AdminUserCreationForm, UserChangeForm

from .models import User


class AccountCreationForm(AdminUserCreationForm):
    """Use the email-based model while retaining Django password hashing."""

    class Meta:
        model = User
        fields = ("email", "first_name", "last_name", "phone_number")


class AccountChangeForm(UserChangeForm):
    """Use Django's protected password display with the custom user model."""

    class Meta:
        model = User
        fields = "__all__"


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    """Expose identity and role state, with changes limited to superusers."""

    add_form = AccountCreationForm
    form = AccountChangeForm
    ordering = ("email",)
    list_display = ("email", "role", "is_active", "email_is_verified", "is_staff")
    list_filter = ("role", "is_active", "email_is_verified", "is_staff")
    search_fields = ("email", "phone_number", "first_name", "last_name")
    readonly_fields = ("last_login", "date_joined")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Contact", {"fields": ("first_name", "last_name", "phone_number")}),
        ("Access", {"fields": (
            "role", "email_is_verified", "is_active", "is_staff", "is_superuser",
            "groups", "user_permissions",
        )}),
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": (
            "email", "first_name", "last_name", "phone_number",
            "role", "email_is_verified", "usable_password", "password1", "password2",
        )}),
    )

    def has_add_permission(self, request):
        """Allow account creation only for Django superusers."""
        return request.user.is_superuser and super().has_add_permission(request)

    def has_change_permission(self, request, obj=None):
        """Prevent staff with view rights from editing account privileges."""
        return request.user.is_superuser and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        """Keep accounts available for audit and order relationships."""
        return False
