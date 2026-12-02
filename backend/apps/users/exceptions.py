
class UserException(Exception):
    """Base exception for user-related operations."""
    pass


class UserAlreadyExists(UserException):
    """Raised when a user already exists."""
    pass


class UserNotFound(UserException):
    """Raised when a requested user does not exist."""
    pass


class UserCreationError(UserException):
    """Raised when user creation fails."""
    pass


class InvalidUserData(UserException):
    """Raised when supplied user data is invalid."""
    pass


class InsufficientUserPermissions(UserException):
    """Raised when a user lacks the required permissions."""
    pass