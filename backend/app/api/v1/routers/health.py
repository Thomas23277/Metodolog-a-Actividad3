import logging

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check(db: AsyncSession | None = Depends(get_db)):
    db_status = "up"
    if db is None:
        db_status = "down"
    else:
        try:
            await db.execute(text("SELECT 1"))
        except Exception as e:
            logger.warning("Health check DB ping failed: %s", e)
            db_status = "down"
    return {"status": "ok", "database": db_status}
