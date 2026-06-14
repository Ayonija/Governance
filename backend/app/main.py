"""
FastAPI application factory.
"""
from contextlib import asynccontextmanager
from typing import Any

import structlog
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import v1_router
from app.application.use_cases import (
    AlreadyDecidedError,
    NotFoundError,
    PermissionError,
    ValidationError,
)
from app.config import get_settings
from app.infrastructure.telemetry import configure_telemetry, instrument_fastapi

_settings = get_settings()
logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_telemetry(_settings)
    logger.info("startup", environment=_settings.environment, version=_settings.app_version)
    yield
    logger.info("shutdown")


def create_app() -> FastAPI:
    app = FastAPI(
        title=_settings.app_name,
        version=_settings.app_version,
        docs_url="/docs" if not _settings.is_production else None,
        redoc_url="/redoc" if not _settings.is_production else None,
        openapi_url="/openapi.json" if not _settings.is_production else None,
        lifespan=lifespan,
    )

    # CORS — tighten origins per environment
    origins = ["*"] if not _settings.is_production else ["https://app.govcopilot.io"]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Routers
    app.include_router(v1_router)

    # Exception handlers
    @app.exception_handler(NotFoundError)
    async def not_found_handler(request: Request, exc: NotFoundError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": str(exc), "resource": exc.resource},
        )

    @app.exception_handler(PermissionError)
    async def permission_handler(request: Request, exc: PermissionError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={"detail": str(exc)},
        )

    @app.exception_handler(ValidationError)
    async def validation_handler(request: Request, exc: ValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"detail": str(exc)},
        )

    @app.exception_handler(AlreadyDecidedError)
    async def already_decided_handler(request: Request, exc: AlreadyDecidedError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": str(exc)},
        )

    # Health check
    @app.get("/health", tags=["system"], include_in_schema=False)
    async def health() -> dict[str, Any]:
        return {"status": "ok", "version": _settings.app_version, "env": _settings.environment}

    # OTEL must be instrumented AFTER the app is created
    instrument_fastapi(app)

    return app


app = create_app()
