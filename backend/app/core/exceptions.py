class AppException(Exception):
    def __init__(self, message: str, status_code: int = 500, detail: str | None = None):
        self.message = message
        self.status_code = status_code
        self.detail = detail
        super().__init__(message)


class NotFoundException(AppException):
    def __init__(self, entity: str, id: str):
        super().__init__(f"{entity} with id {id} not found", status_code=404)


class TenantMismatchError(AppException):
    def __init__(self):
        super().__init__("Tenant mismatch", status_code=403)


class UnauthorizedError(AppException):
    def __init__(self, message: str = "Not authenticated"):
        super().__init__(message, status_code=401)


class ForbiddenError(AppException):
    def __init__(self, message: str = "Forbidden"):
        super().__init__(message, status_code=403)
