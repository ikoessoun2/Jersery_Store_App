"""Issue a masked CSRF token without exposing the browser's cookie secret."""

from django.middleware.csrf import get_token
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class CsrfTokenView(APIView):
    """Bootstrap CSRF for sign-in and writes, including cross-origin trusted clients."""

    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Authentication"], summary="Get a browser CSRF token",
        responses=inline_serializer("BrowserCsrfToken", fields={"csrf_token": serializers.CharField()}),
    )
    def get(self, request):
        """Set the cookie through Django middleware and return a non-cacheable masked token."""
        return Response({"csrf_token": get_token(request)}, headers={"Cache-Control": "no-store"})
