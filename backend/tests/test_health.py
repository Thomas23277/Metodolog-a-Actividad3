import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestHealthEndpoint:
    async def test_health_returns_200_and_status(self, async_client: AsyncClient):
        response = await async_client.get("/health")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"

    async def test_health_includes_database_field(self, async_client: AsyncClient):
        response = await async_client.get("/health")
        body = response.json()
        assert "database" in body
