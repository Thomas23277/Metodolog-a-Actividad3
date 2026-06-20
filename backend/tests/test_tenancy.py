import uuid

import pytest

from app.core.exceptions import TenantMismatchError
from app.core.tenancy import get_current_tenant_id, set_current_tenant_id


class TestTenancyContext:
    def setup_method(self):
        set_current_tenant_id(None)

    def test_set_and_get(self):
        tenant_id = uuid.uuid4()
        set_current_tenant_id(tenant_id)
        assert get_current_tenant_id() == tenant_id

    def test_update_value(self):
        tid1 = uuid.uuid4()
        tid2 = uuid.uuid4()
        set_current_tenant_id(tid1)
        assert get_current_tenant_id() == tid1
        set_current_tenant_id(tid2)
        assert get_current_tenant_id() == tid2

    def test_get_without_set_raises(self):
        set_current_tenant_id(None)
        with pytest.raises(TenantMismatchError):
            get_current_tenant_id()
