"""Provide the querysets used for catalog lookups and public reads."""

from .models import Category, Product, ProductImage, ProductVariant, Size


class CatalogRepository:
    """Keep catalog visibility rules aligned across the service and HTTP layers."""

    categories = Category.objects.filter(deleted=False).order_by("pk")
    products = Product.objects.filter(deleted=False).select_related("category").order_by("pk")
    sizes = Size.objects.order_by("pk")
    variants = ProductVariant.objects.filter(product__deleted=False).select_related("product", "size").order_by("pk")
    images = ProductImage.objects.filter(product__deleted=False).select_related("product").order_by("pk")
