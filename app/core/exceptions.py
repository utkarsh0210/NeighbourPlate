"""
Custom exception hierarchy.

Business logic raises these instead of generic Exceptions or raw
HTTPExceptions scattered through routers. This keeps error handling
consistent and makes it trivial to change the HTTP status code or
response shape for a whole category of errors in one place
(see app/main.py for the registered handlers).
"""


class NeighbourPlateError(Exception):
    """Base class for all application-specific errors."""

    status_code: int = 500
    default_message: str = "Something went wrong. Please try again."

    def __init__(self, message: str | None = None):
        self.message = message or self.default_message
        super().__init__(self.message)


class NotFoundError(NeighbourPlateError):
    status_code = 404
    default_message = "The requested resource was not found."


class ValidationError(NeighbourPlateError):
    status_code = 422
    default_message = "The provided data is invalid."


class AuthenticationError(NeighbourPlateError):
    status_code = 401
    default_message = "Could not validate credentials."


class PermissionDeniedError(NeighbourPlateError):
    status_code = 403
    default_message = "You don't have permission to perform this action."


class ConflictError(NeighbourPlateError):
    status_code = 409
    default_message = "This action conflicts with the current state of the resource."


# --- Domain-specific errors ---

class MealUnavailableError(ConflictError):
    default_message = "This meal is no longer available (sold out or order window closed)."


class OrderWindowClosedError(ConflictError):
    default_message = "The ordering window for this meal has closed."


class BuyerRestrictedError(PermissionDeniedError):
    default_message = (
        "This account is temporarily restricted from placing orders due to "
        "repeated no-shows or late cancellations."
    )


class InvalidOrderStateError(ConflictError):
    default_message = "This action can't be performed on the order in its current state."
