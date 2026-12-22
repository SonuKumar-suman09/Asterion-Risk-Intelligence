"""FastAPI application entrypoint for ASTERION."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.alerts import router as alerts_router
from app.api.analytics import router as analytics_router
from app.api.auth import router as auth_router
from app.api.datasets import router as datasets_router
from app.api.explanations import router as explanations_router
from app.api.models import router as models_router
from app.api.monitoring import router as monitoring_router
from app.api.predictions import router as predictions_router
from app.api.reports import router as reports_router
from app.api.scenarios import router as scenarios_router
from app.core.bootstrap import bootstrap_initial_admin_from_env
from app.core.config import get_settings
from app.core.logging_config import configure_logging

logger = configure_logging()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    is_prod = settings.environment.strip().lower() == "production"

    if is_prod and "change-in-production" in settings.jwt_secret_key:
        raise RuntimeError(
            "JWT_SECRET_KEY must be set to a strong secret in production."
        )

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        bootstrap_initial_admin_from_env()
        yield

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url=None if is_prod else "/docs",
        redoc_url=None if is_prod else "/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.error(
            "Unhandled error on %s %s: %s",
            request.method,
            request.url.path,
            type(exc).__name__,
        )
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected internal error occurred."},
        )

    app.include_router(auth_router, prefix=settings.api_v1_prefix)
    app.include_router(datasets_router, prefix=settings.api_v1_prefix)
    app.include_router(models_router, prefix=settings.api_v1_prefix)
    app.include_router(predictions_router, prefix=settings.api_v1_prefix)
    app.include_router(explanations_router, prefix=settings.api_v1_prefix)
    app.include_router(analytics_router, prefix=settings.api_v1_prefix)
    app.include_router(alerts_router, prefix=settings.api_v1_prefix)
    app.include_router(scenarios_router, prefix=settings.api_v1_prefix)
    app.include_router(monitoring_router, prefix=settings.api_v1_prefix)
    app.include_router(reports_router, prefix=settings.api_v1_prefix)

    @app.get("/health", tags=["Health"])
    def health_check() -> dict[str, str]:
        """Return service health status and version."""
        return {
            "status": "ok",
            "service": settings.app_name,
            "version": settings.app_version,
            "environment": settings.environment,
        }

    return app


app = create_app()
