class AppError(Exception):
    """A business rule failure that is safe to show to the user."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message = message
        self.status = status


def not_found(what: str) -> AppError:
    return AppError(f"{what} not found", 404)
