"""Administrator-only API actions for managing accounts by role."""

from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import mixins, status, viewsets
from rest_framework.filters import SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from backend.pagination import AdministrativePagination

from .exceptions import InvalidUserData, UserAlreadyExists, UserCreationError
from .models import User
from .permissions import IsAdministrator
from .serializer import AccountCreateSerializer, AccountSerializer, AccountUpdateSerializer
from .service import UserService


ACCESS_ERRORS = {
    401: OpenApiResponse(description="A valid access cookie is required."),
    403: OpenApiResponse(description="The authenticated account must be an administrator."),
}
NOT_FOUND = OpenApiResponse(description="No account with this ID belongs to this collection.")
INVALID_DATA = OpenApiResponse(description="One or more submitted fields are invalid.")
CONFLICT = OpenApiResponse(description="An account already uses this email or phone number.")


@extend_schema_view(
    list=extend_schema(
        summary="List accounts in this role",
        responses={200: AccountSerializer(many=True), **ACCESS_ERRORS},
    ),
    retrieve=extend_schema(
        summary="Retrieve an account in this role",
        responses={200: AccountSerializer, 404: NOT_FOUND, **ACCESS_ERRORS},
    ),
)
class ManagedAccountViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    """Share account management behavior between administrator and customer routes.

    Every operation requires an administrator. Filtering by role before object
    lookup keeps a valid ID from resolving through the wrong collection.
    """

    permission_classes = [IsAdministrator]
    serializer_class = AccountSerializer
    pagination_class = AdministrativePagination
    filter_backends = [SearchFilter, DjangoFilterBackend]
    filterset_fields = ["is_active", "email_is_verified"]
    search_fields = ["email", "first_name", "last_name", "phone_number"]
    queryset = User.objects.none()
    lookup_value_regex = r"[0-9]+"
    _service = UserService()

    def get_queryset(self):
        """Return accounts that belong to this route, ordered for stable pagination."""
        return User.objects.filter(role=self.role).order_by("pk")

    @extend_schema(
        summary="Create an account in this role",
        request=AccountCreateSerializer,
        responses={
            201: AccountSerializer,
            400: INVALID_DATA,
            409: CONFLICT,
            500: OpenApiResponse(description="Account creation failed."),
            **ACCESS_ERRORS,
        },
    )
    def create(self, request):
        """Validate the submitted details and return the created account without its password."""
        serializer = AccountCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            account = self.create_account(**serializer.validated_data)
        except UserAlreadyExists as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        except InvalidUserData as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except UserCreationError:
            return Response(
                {"detail": f"{self.role.label} creation failed."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(self.get_serializer(account).data, status=status.HTTP_201_CREATED)

    @extend_schema(
        summary="Update contact details or activation state",
        description="Set is_active to false to deactivate the account and deny further login, access, and refresh.",
        request=AccountUpdateSerializer,
        responses={
            200: AccountSerializer,
            400: INVALID_DATA,
            404: NOT_FOUND,
            409: CONFLICT,
            **ACCESS_ERRORS,
        },
    )
    def partial_update(self, request, *args, **kwargs):
        """Apply only validated fields and return the updated account or a conflict."""
        account = self.get_object()
        serializer = AccountUpdateSerializer(account, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        try:
            self._service.update_account(account, serializer.validated_data)
        except UserAlreadyExists as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)

        return Response(self.get_serializer(account).data)


@extend_schema(tags=["Administrator Accounts"])
class AdminUserViewSet(ManagedAccountViewSet):
    """Manage administrator accounts and preserve the administrator creation path."""

    role = User.Role.ADMINISTRATOR

    def create_account(self, **details):
        """Create an administrator through the existing service and password policy."""
        return self._service.create_admin(**details)


@extend_schema(tags=["Customer Accounts"])
class CustomerUserViewSet(ManagedAccountViewSet):
    """Allow administrators to manage customer accounts."""

    role = User.Role.CUSTOMER

    def create_account(self, **details):
        """Create a customer through the service with ordinary account privileges."""
        return self._service.create_customer(**details)


class OwnProfileView(APIView):
    """Expose the profile of the account identified by the access cookie."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["My Account"],
        summary="Read your own profile",
        responses={
            200: AccountSerializer,
            401: OpenApiResponse(description="A valid access cookie is required."),
        },
    )
    def get(self, request):
        """Serialize the authenticated account without accepting a target account ID."""
        return Response(AccountSerializer(request.user).data)
