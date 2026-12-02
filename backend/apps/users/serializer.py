from rest_framework import serializers
from apps.users.models import User


class AdministratorSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "phone_number",
            "password",
            "role",
        ]

        extra_kwargs = {
            "password": {"write_only": True}
        }