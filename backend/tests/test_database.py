import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
class TestDatabaseConnection:
    async def test_select_one_returns_result(self, db_session: AsyncSession):
        result = await db_session.execute(text("SELECT 1"))
        value = result.scalar_one()
        assert value == 1

    async def test_session_closes_on_exception(self, db_session: AsyncSession):
        with pytest.raises(RuntimeError, match="forced"):
            async with db_session as session:
                await session.execute(text("SELECT 1"))
                raise RuntimeError("forced error")
        # Session auto-creates a new implicit transaction after rollback
        # in async SQLAlchemy 2.0; verify it's still usable
        result = await db_session.execute(text("SELECT 1"))
        assert result.scalar_one() == 1
