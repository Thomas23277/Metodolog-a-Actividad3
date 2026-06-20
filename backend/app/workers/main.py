"""Worker entrypoint — placeholder.

RESERVADO: la tecnología real de la cola se define en ADR-003.
C-01 implementa solo un loop no-op para validar el arranque del worker.
"""

import asyncio
import logging

logger = logging.getLogger(__name__)


async def main():
    logger.info("Worker starting (placeholder)")
    try:
        while True:
            await asyncio.sleep(3600)
    except asyncio.CancelledError:
        logger.info("Worker stopped")


if __name__ == "__main__":
    asyncio.run(main())
