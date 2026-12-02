from .models import User
from .exceptions import UserAlreadyExists, UserCreationError
from django.db import IntegrityError, DatabaseError

class UserRepository:
    def __init__(self):
        self.model = User


    def create_admin(self, email, password, first_name, last_name, phone_number):
        try:
            return self.model.objects.create_superuser(
                first_name=first_name,
                last_name=last_name,
                phone_number=phone_number,
                password=password,
                email=email,
                role=self.model.Role.ADMINISTRATOR,
                is_staff= True,
                is_active= True,
                is_superuser= True,
            )

        except IntegrityError as exc:
            raise UserAlreadyExists(
                "A user with the supplied unique details already exists."
            ) from exc

        except DatabaseError as exc:
            raise UserCreationError(
                "Unable to create administrator."
            ) from exc

    def create_customer():
        pass


    def update_user(self, user_id, **kwargs):
        try:
            user = self.model.objects.get(id=user_id)
            for key, value in kwargs.items():
                setattr(user, key, value)
            user.save()
            return user
        except self.model.DoesNotExist:
            raise UserCreationError("User not found.")

    def delete_user():
        pass