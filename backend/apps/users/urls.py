from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AdminUserViewSet

# Register the URL namespace for this application.
app_name = "users"
router = DefaultRouter()
router.register(r'admin', AdminUserViewSet, basename='admin')


urlpatterns = [
    path('', include(router.urls)),
]