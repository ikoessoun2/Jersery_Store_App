"""Expose catalog relationships for inspection in Django admin."""

from django.contrib import admin

from backend.admin import ReadOnlyAdmin
from .models import Category, Product, ProductImage, ProductVariant, Size


@admin.register(Category)
class CategoryAdmin(ReadOnlyAdmin):
    """Show category names and their soft-deletion state."""

    list_display = ("name", "deleted")
    list_filter = ("deleted",)
    search_fields = ("name", "description")


@admin.register(Product)
class ProductAdmin(ReadOnlyAdmin):
    """Let staff find products by name or category."""

    list_display = ("name", "category", "deleted", "updated_at")
    list_filter = ("deleted", "category")
    list_select_related = ("category",)
    search_fields = ("name", "category__name")


@admin.register(Size)
class SizeAdmin(ReadOnlyAdmin):
    """Show the reusable size labels used by variants."""

    search_fields = ("name",)


@admin.register(ProductVariant)
class ProductVariantAdmin(ReadOnlyAdmin):
    """Show SKU, price, and size alongside the parent product."""

    list_display = ("sku", "product", "size", "price")
    list_filter = ("size", "product__deleted")
    list_select_related = ("product", "size")
    search_fields = ("sku", "product__name")


@admin.register(ProductImage)
class ProductImageAdmin(ReadOnlyAdmin):
    """Show which product images are marked as primary."""

    list_display = ("product", "image", "is_primary", "alt_text")
    list_filter = ("is_primary",)
    list_select_related = ("product",)
    search_fields = ("product__name", "alt_text")
