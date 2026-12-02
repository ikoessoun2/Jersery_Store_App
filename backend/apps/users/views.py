from drf_spectacular.utils import extend_schema, OpenApiResponse
from rest_framework import serializers, status, viewsets
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .serializer import AdministratorSerializer
from .service import UserService
from .exceptions import InvalidUserData, UserAlreadyExists, UserCreationError
from rest_framework.exceptions import ValidationError
from .permissions import IsAdministrator


class AdminUserViewSet(viewsets.ViewSet):

    serializer_class = AdministratorSerializer
    _service = UserService()


    def get_permissions(self):
        """
        Determine permissions based on the requested action.

        Returns:
            list: Permission instances required for the action.
        """

        permission_map = {
            "list": [IsAuthenticated, IsAdministrator],
            "retrieve": [IsAuthenticated, IsAdministrator],
            "create": [IsAuthenticated, IsAdministrator],
            "update": [IsAuthenticated, IsAdministrator],
            "partial_update": [IsAuthenticated, IsAdministrator],
            "destroy": [IsAuthenticated, IsAdministrator],
        }

        classes = permission_map.get(
            self.action,
            [IsAuthenticated, IsAdministrator]
        )

        return [permission() for permission in classes]

    
    @extend_schema(
        operation_id="list_administrators",
        summary="List administrators",
        description="Retrieve a list of all registered administrators.",
        responses={
            200: AdministratorSerializer(many=True),
            401: OpenApiResponse(description="Authentication required."),
            403: OpenApiResponse(description="Permission denied."),
        },
        tags=["Administrators"]
    )
    def list(self, request):
        """
        Return a response confirming administrator access.

        Args:
            request: The incoming HTTP request.

        Returns:
            Response: Confirmation of successful authorization.
        """
        return Response(
            {"message": "Administrator access granted."},
            status=status.HTTP_200_OK
        )

    def retrieve(self, request, pk=None):
        pass



    @extend_schema(
        operation_id="create_administrator",
        summary="Create administrator",
        description="Create a new administrator account.",
        request=AdministratorSerializer,
        responses={
            201: AdministratorSerializer,
            400: OpenApiResponse(description="Invalid request data."),
            401: OpenApiResponse(description="Authentication required."),
            403: OpenApiResponse(description="Permission denied."),
            409: OpenApiResponse(description="Administrator already exists."),
            500: OpenApiResponse(description="Internal server error."),
        },
        tags=["Administrators"]
    )

    def create(self, request):
        serializer = self.serializer_class(data=request.data)

        # 1. Validate request data
        try:
            serializer.is_valid(raise_exception=True)

        except ValidationError as exc:
            email_errors = exc.detail.get("email", [])

            # Duplicate email is a conflict, not ordinary invalid input.
            if any(
                getattr(error, "code", None) == "unique"
                for error in email_errors
            ):
                return Response(
                    {"detail": "A user with this email already exists."},
                    status=status.HTTP_409_CONFLICT
                )

            raise

        # 2. Check required fields
        required_fields = {
            "email",
            "password",
            "first_name",
            "last_name",
            "phone_number",
        }

        validated_data = serializer.validated_data
        missing_fields = required_fields - validated_data.keys()

        if missing_fields:
            return Response(
                {
                    "detail": "Missing required fields.",
                    "missing_fields": sorted(missing_fields),
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # 3. Create administrator
        try:
            administrator = self._service.create_admin(
                **validated_data
            )

            response_serializer = self.serializer_class(administrator)

            return Response(
                response_serializer.data,
                status=status.HTTP_201_CREATED
            )

        except UserAlreadyExists as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_409_CONFLICT
            )

        except InvalidUserData as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST
            )

        except UserCreationError:
            return Response(
                {"detail": "Administrator creation failed."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def update(self, request, pk=None):
        if pk is None:
            return Response(
                {"detail": "User ID is required for update."},
                status=status.HTTP_400_BAD_REQUEST
            )
        

    def partial_update(self, request, pk=None):
        pass

    def destroy(self, request, pk=None):
        pass