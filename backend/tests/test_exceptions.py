import pytest

from app.core.exceptions import (
    AppException,
    ForbiddenError,
    NotFoundException,
    TenantMismatchError,
    UnauthorizedError,
)


class TestAppException:
    def test_app_exception_defaults(self):
        exc = AppException("something went wrong")
        assert exc.message == "something went wrong"
        assert exc.status_code == 500
        assert exc.detail is None

    def test_app_exception_with_detail(self):
        exc = AppException("fail", status_code=400, detail="extra info")
        assert exc.message == "fail"
        assert exc.status_code == 400
        assert exc.detail == "extra info"


class TestNotFoundException:
    def test_not_found_format(self):
        exc = NotFoundException("User", "abc-123")
        assert exc.message == "User with id abc-123 not found"
        assert exc.status_code == 404


class TestTenantMismatchError:
    def test_tenant_mismatch(self):
        exc = TenantMismatchError()
        assert exc.message == "Tenant mismatch"
        assert exc.status_code == 403


class TestUnauthorizedError:
    def test_unauthorized_default(self):
        exc = UnauthorizedError()
        assert exc.message == "Not authenticated"
        assert exc.status_code == 401

    def test_unauthorized_custom_message(self):
        exc = UnauthorizedError("Custom auth error")
        assert exc.message == "Custom auth error"


class TestForbiddenError:
    def test_forbidden_default(self):
        exc = ForbiddenError()
        assert exc.message == "Forbidden"
        assert exc.status_code == 403

    def test_forbidden_custom_message(self):
        exc = ForbiddenError("Custom forbidden")
        assert exc.message == "Custom forbidden"


class TestExceptionHierarchy:
    def test_appexception_is_base(self):
        assert issubclass(NotFoundException, AppException)
        assert issubclass(TenantMismatchError, AppException)
        assert issubclass(UnauthorizedError, AppException)
        assert issubclass(ForbiddenError, AppException)
