"""Quick check: list all tables in the public schema."""
import asyncio
from app.core.config import Settings
from sqlalchemy import text
from app.core.database import create_engine

async def main():
    s = Settings()
    e = create_engine(s.DATABASE_URL)
    async with e.connect() as c:
        result = await c.execute(
            text("SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY table_name")
        )
        for row in result:
            print(f"  {row[0]}")
    await e.dispose()

asyncio.run(main())
