"""Register the mounted catalog resources with the DRF router."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CategoryViewSet, ProductImageViewSet, ProductVariantViewSet, ProductViewSet, SizeViewSet


router = DefaultRouter()
router.register("categories", CategoryViewSet, basename="category")
router.register("products", ProductViewSet, basename="product")
router.register("product-images", ProductImageViewSet, basename="product-image")
router.register("sizes", SizeViewSet, basename="size")
router.register("product-variants", ProductVariantViewSet, basename="product-variant")

urlpatterns = [path("", include(router.urls))]
