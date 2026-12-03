"""Bound page sizes and preserve the original catalog list response by default."""

from rest_framework.pagination import PageNumberPagination


class AdministrativePagination(PageNumberPagination):
    """Use a consistent page envelope and cap the requested row count."""

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


class OptionalCatalogPagination(AdministrativePagination):
    """Only paginate catalog lists when a client supplies a page or size."""

    def paginate_queryset(self, queryset, request, view=None):
        """Leave existing unpaged catalog consumers on the original list contract."""
        if not {"page", "page_size"}.intersection(request.query_params):
            return None
        return super().paginate_queryset(queryset, request, view)

    def get_paginated_response_schema(self, schema):
        """Document both the raw array and the requested page envelope."""
        return {"oneOf": [schema, super().get_paginated_response_schema(schema)]}
