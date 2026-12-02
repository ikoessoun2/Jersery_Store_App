from .repository import UserRepository
from .exceptions import UserCreationError, UserAlreadyExists, InvalidUserData
import re
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

class UserService:
    def __init__(self):
        self.repository = UserRepository()



    def validate_password(self, password):
        try:
            validate_password(password)
        except ValidationError as exc:
            raise InvalidUserData("; ".join(exc.messages))

        return password

    def validate_phone_number(self,phone_number):
        pattern = r"^\+[0-9]+$"

        if not re.fullmatch(pattern, phone_number):
            raise InvalidUserData(
                "Phone number must start with '+' followed by digits only."
            )

    def create_admin( self, email, password, first_name, last_name, phone_number):
        self.validate_phone_number(phone_number)
        self.validate_password(password)
        required_fields = {
            "email": email,
            "password": password,
            "first_name": first_name,
            "last_name": last_name,
            "phone_number": phone_number,
        }

        for field, value in required_fields.items():
            if not value or not str(value).strip():
                raise InvalidUserData(
                    f"{field.replace('_', ' ').title()} is required."
                )
        try:
            return self.repository.create_admin(email=email, password=password, first_name=first_name, last_name=last_name, phone_number=phone_number)
        except UserAlreadyExists:
                print("UserAlreadyExists sir")
                raise

        except UserCreationError as exc:
            raise UserCreationError(
                f"Administrator creation failed: {exc}"
            ) from exc


    def update_admin(self, user_id, **kwargs):
        if 'phone_number' in kwargs:
            self.validate_phone_number(kwargs['phone_number'])
        if 'password' in kwargs:
            self.validate_password(kwargs['password'])

        try:
            return self.repository.update_user(user_id, **kwargs)
        except UserCreationError as exc:
            raise UserCreationError(
                f"Administrator update failed: {exc}"
            ) from exc
