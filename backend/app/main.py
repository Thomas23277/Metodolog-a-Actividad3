import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.config import Settings
from app.core.database import create_engine, create_session_factory
from app.core.dependencies import set_session_factory
from app.core.exceptions import AppException
from app.core.logging import setup_logging
from app.core.observability import instrument_fastapi, setup_observability
from app.api.v1.routers.auth import router as auth_router
from app.api.v1.routers.asignaciones import router as asignaciones_router
from app.api.v1.routers.carreras import router as carreras_router
from app.api.v1.routers.cohortes import router as cohortes_router
from app.api.v1.routers.health import router as health_router
from app.api.v1.routers.materias import router as materias_router
from app.api.v1.routers.padron import router as padron_router
from app.api.v1.routers.usuarios import router as usuarios_router

logger = logging.getLogger(__name__)

_engine = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _engine
    settings = Settings()
    setup_logging()
    setup_observability(
        service_name=settings.OTEL_SERVICE_NAME,
        otlp_endpoint=settings.OTEL_EXPORTER_OTLP_ENDPOINT,
        enabled=settings.OTEL_ENABLED,
    )
    _engine = create_engine(settings.DATABASE_URL)
    session_factory = create_session_factory(_engine)
    set_session_factory(session_factory)
    logger.info("Application started", extra={"service": settings.OTEL_SERVICE_NAME})
    yield
    if _engine:
        await _engine.dispose()
    logger.info("Application shut down")


def create_app() -> FastAPI:
    from app.core.config import Settings as SettingsLocal
    app = FastAPI(
        title="activia-trace",
        version="0.1.0",
        lifespan=lifespan,
    )

    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"message": exc.message, "detail": exc.detail},
        )

    app.include_router(auth_router)
    app.include_router(asignaciones_router)
    app.include_router(carreras_router)
    app.include_router(cohortes_router)
    app.include_router(health_router)
    app.include_router(materias_router)
    app.include_router(padron_router)
    app.include_router(usuarios_router)
    settings = SettingsLocal()
    if settings.OTEL_ENABLED:
        instrument_fastapi(app)
    return app


_app_instance: FastAPI | None = None


def get_app() -> FastAPI:
    global _app_instance
    if _app_instance is None:
        _app_instance = create_app()
    return _app_instance


app = get_app()
