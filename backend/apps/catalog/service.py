"""Apply catalog business rules and persist validated writes."""

from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from rest_framework.exceptions import ValidationError

from .exceptions import ResourceConflictException, ResourceNotFoundException
from .models import Category, Product, ProductImage, ProductVariant, Size
from .repository import CatalogRepository


class CatalogService:
    """Persist validated data and translate storage conflicts into API errors."""

    duplicate_message = "A record with these details already exists."

    @classmethod
    def create(cls, data):
        """Insert the validated record and return it for serialization."""
        try:
            with transaction.atomic():
                return cls.model.objects.create(**data)
        except IntegrityError as exc:
            cls.raise_unique_conflict(exc)

    @classmethod
    def update(cls, instance, data):
        """Apply supplied fields to a row locked by the calling view."""
        for field, value in data.items():
            setattr(instance, field, value)
        try:
            with transaction.atomic():
                instance.save()
        except IntegrityError as exc:
            cls.raise_unique_conflict(exc)

    @staticmethod
    def delete(instance):
        """Delete an unreferenced row or return conflict for a protected relation."""
        try:
            instance.delete()
        except ProtectedError as exc:
            raise ResourceConflictException(
                "This record is referenced by another catalog or inventory record."
            ) from exc

    @classmethod
    def raise_unique_conflict(cls, error):
        """Map PostgreSQL unique violations and propagate other database errors."""
        if getattr(error.__cause__, "sqlstate", None) == "23505":
            raise ResourceConflictException(cls.duplicate_message) from error
        raise error

    @classmethod
    def check_name(cls, queryset, data, instance=None):
        """Check a submitted name against other rows in the supplied queryset."""
        if "name" not in data:
            return
        queryset = queryset.filter(name__iexact=data["name"])
        if instance is not None:
            queryset = queryset.exclude(pk=instance.pk)
        if queryset.exists():
            raise ResourceConflictException(cls.duplicate_message)


class CategoryService(CatalogService):
    """Check category names and keep referenced categories visible."""

    model = Category
    duplicate_message = "A category with this name already exists."

    @classmethod
    def create(cls, data):
        """Reject duplicate active names and insert the category."""
        cls.check_name(CatalogRepository.categories, data)
        return super().create(data)

    @classmethod
    def update(cls, instance, data):
        """Reject duplicate names while preserving fields omitted from PATCH."""
        cls.check_name(CatalogRepository.categories, data, instance)
        super().update(instance, data)

    @staticmethod
    def delete(instance):
        """Soft-delete an empty category or reject deletion when products refer to it."""
        if instance.products.exists():
            raise ResourceConflictException("Cannot delete a category that has associated products.")
        instance.deleted = True
        instance.save(update_fields=["deleted"])


class ProductService(CatalogService):
    """Keep product assignments within active categories and preserve deleted rows."""

    model = Product
    duplicate_message = "A product with this name already exists."

    @staticmethod
    def lock_category(category):
        """Coordinate assignment with category deletion and reject a deleted category."""
        if not CatalogRepository.categories.select_for_update().filter(pk=category.pk).first():
            raise ResourceNotFoundException("Category was not found.")

    @classmethod
    def create(cls, data):
        """Create a product while its category remains active."""
        cls.lock_category(data["category"])
        return super().create(data)

    @classmethod
    def update(cls, instance, data):
        """Check category reassignment and conflicting names before updating."""
        if "category" in data:
            cls.lock_category(data["category"])
        if "name" in data and CatalogRepository.products.filter(
            name=data["name"]
        ).exclude(pk=instance.pk).exists():
            raise ResourceConflictException(cls.duplicate_message)
        super().update(instance, data)

    @staticmethod
    def delete(instance):
        """Soft-delete the product and record when it was modified."""
        instance.deleted = True
        instance.save(update_fields=["deleted", "updated_at"])


class SizeService(CatalogService):
    """Check case-insensitive size names and protect sizes referenced by variants."""

    model = Size
    duplicate_message = "A size with this name already exists."

    @classmethod
    def create(cls, data):
        """Reject a conflicting name before inserting the size."""
        cls.check_name(CatalogRepository.sizes, data)
        return super().create(data)

    @classmethod
    def update(cls, instance, data):
        """Check other sizes before applying an explicit name change."""
        cls.check_name(CatalogRepository.sizes, data, instance)
        super().update(instance, data)


class ProductVariantService(CatalogService):
    """Persist SKU and size combinations only for active products."""

    model = ProductVariant
    duplicate_message = "A variant with this SKU or product and size already exists."

    @staticmethod
    def lock_product(product_id):
        """Coordinate variant writes with product deletion."""
        if not CatalogRepository.products.select_for_update().filter(pk=product_id).first():
            raise ValidationError({"product": "Product was not found."})

    @classmethod
    def create(cls, data):
        """Check product availability before inserting the variant."""
        cls.lock_product(data["product"].pk)
        return super().create(data)

    @classmethod
    def update(cls, instance, data):
        """Check the effective product even when the request omits it."""
        product = data.get("product")
        cls.lock_product(product.pk if product is not None else instance.product_id)
        super().update(instance, data)


class ProductImageService(CatalogService):
    """Maintain the primary-image rule for the product gallery."""

    model = ProductImage
    duplicate_message = "A primary image already exists for this product."

    @staticmethod
    def prepare_primary(product_id, is_primary, image_id=None):
        """Lock the active product and demote its previous primary image if needed."""
        if not CatalogRepository.products.select_for_update().filter(pk=product_id).first():
            raise ValidationError({"product": "Product was not found."})
        if is_primary:
            CatalogRepository.images.filter(
                product_id=product_id, is_primary=True
            ).exclude(pk=image_id).update(is_primary=False)

    @classmethod
    def create(cls, data):
        """Switch the primary image and insert its metadata in the caller's transaction."""
        cls.prepare_primary(data["product"].pk, data.get("is_primary", False))
        return super().create(data)

    @classmethod
    def update(cls, instance, data):
        """Apply primary-image changes against the destination product."""
        product = data.get("product")
        product_id = product.pk if product is not None else instance.product_id
        cls.prepare_primary(product_id, data.get("is_primary", instance.is_primary), instance.pk)
        super().update(instance, data)
