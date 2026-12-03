"""Validate catalog inputs and define public response fields."""

from io import BytesIO
from uuid import uuid4

from django.core.files.base import ContentFile
from drf_spectacular.utils import extend_schema_field
from PIL import Image

from rest_framework import serializers

from .models import Category, Product, ProductImage, ProductVariant, Size


class CategorySerializer(serializers.ModelSerializer):
    """Expose a category without its internal deletion flag."""

    class Meta:
        model = Category
        fields = ("id", "name", "description")
        extra_kwargs = {"name": {"validators": []}}


class ProductImageSerializer(serializers.ModelSerializer):
    """Expose gallery metadata and accept validated image uploads."""

    def validate_image(self, upload):
        """Bound image size and store a re-encoded copy without client metadata."""
        formats = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}
        image_format = upload.image.format
        if image_format not in formats:
            raise serializers.ValidationError("Upload a JPEG, PNG, or WebP image.")
        if upload.size > 5 * 1024 * 1024 or max(upload.image.size) > 4096:
            raise serializers.ValidationError("Images must be at most 5 MB and 4096 pixels on either side.")
        upload.seek(0)
        try:
            with Image.open(upload) as source:
                mode = "RGB" if image_format == "JPEG" else "RGBA"
                result = BytesIO()
                source.convert(mode).save(result, format=image_format)
        except (OSError, ValueError) as exc:
            raise serializers.ValidationError("Unable to read this image.") from exc
        if result.tell() > 5 * 1024 * 1024:
            raise serializers.ValidationError("The processed image exceeds 5 MB.")
        return ContentFile(result.getvalue(), name=f"{uuid4()}.{formats[image_format]}")

    def validate_product(self, product):
        """Keep an existing image under its original product lock and visibility scope."""
        if self.instance and product.pk != self.instance.product_id:
            raise serializers.ValidationError("Upload a new copy to add this image to another product.")
        return product

    class Meta:
        model = ProductImage
        fields = ("id", "product", "image", "is_primary", "alt_text")
        # The service switches the primary image transactionally.
        validators = []


class ProductSerializer(serializers.ModelSerializer):
    """Expose a product and its category without internal fields."""

    category_name = serializers.CharField(source="category.name", read_only=True)
    images = ProductImageSerializer(read_only=True, many=True)
    primary_image = serializers.SerializerMethodField()

    @extend_schema_field(ProductImageSerializer(allow_null=True))
    def get_primary_image(self, product):
        """Select the nominated primary photo or the first gallery image."""
        images = list(product.images.all())
        primary = next((image for image in images if image.is_primary), images[0] if images else None)
        return ProductImageSerializer(primary, context=self.context).data if primary else None

    class Meta:
        model = Product
        fields = ("id", "category", "category_name", "name", "description", "primary_image", "images")


class SizeSerializer(serializers.ModelSerializer):
    """Validate the name of a reusable size label."""

    class Meta:
        model = Size
        fields = ("id", "name")


class ProductVariantSerializer(serializers.ModelSerializer):
    """Expose the SKU, decimal price, and relationships of a variant."""

    product_name = serializers.CharField(source="product.name", read_only=True)
    size_name = serializers.CharField(source="size.name", read_only=True)

    class Meta:
        model = ProductVariant
        fields = ("id", "product", "product_name", "size", "size_name", "sku", "price")
        # Database constraints handle uniqueness for both ordinary and concurrent writes.
        validators = []
        extra_kwargs = {"sku": {"validators": []}}


