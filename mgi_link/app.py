"""FastAPI host for mgi-link (thin: health + service info + data bootstrap)."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from mgi_link import __version__
from mgi_link.buildinfo import build_info
from mgi_link.config import settings
from mgi_link.logging_config import configure_logging
from mgi_link.mcp.service_adapters import reset_mgi_service
from mgi_link.services.refresh import (
    bootstrap_data,
    start_refresh_scheduler,
    stop_refresh_scheduler,
)

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None]:
    """Bootstrap the MGI index and (optionally) start the refresh scheduler."""
    logger = configure_logging()
    logger.info("mgi-link starting", host=settings.host, port=settings.port)
    await bootstrap_data(settings.data, logger)
    refresh_task = start_refresh_scheduler(settings.data, logger)
    try:
        yield
    finally:
        await stop_refresh_scheduler(refresh_task)
        reset_mgi_service()
        logger.info("mgi-link shutting down")


def _assert_cors_safe(*, allow_credentials: bool, origins: list[str]) -> None:
    """Reject the credentials-with-wildcard CORS footgun at startup.

    A wildcard origin combined with credentials is forbidden by the Fetch
    standard and would broadcast this unauthenticated backend to any site.
    """
    if allow_credentials and "*" in origins:
        raise RuntimeError("Insecure CORS: allow_credentials=True with wildcard '*' origin")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="mgi-link",
        description="MCP/API server grounding mouse genetics in the MGI dataset.",
        version=__version__,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # Unauthenticated backend: it holds no cookies/session, so credentials are
    # meaningless. Keep the existing method list (GET serves /health and /).
    allow_credentials = False
    _assert_cors_safe(allow_credentials=allow_credentials, origins=settings.cors_origins)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=allow_credentials,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.get("/health")
    async def health() -> dict[str, Any]:
        """Liveness, build provenance, and the verified served data release identity."""
        from mgi_link.exceptions import DataUnavailableError
        from mgi_link.immutable_data import expected_identity, verify_runtime_identity

        payload: dict[str, Any] = {
            "status": "ok",
            "version": __version__,
            "transport": "streamable-http-stateless",
            "service": "mgi-link",
            **build_info(),
        }
        try:
            # First call hashes the whole index (hundreds of MB): keep it off the loop.
            actual = await asyncio.to_thread(
                verify_runtime_identity, settings.data.db_path, settings.immutable_data
            )
        except DataUnavailableError, OSError:
            # A local dev build (not a restored release) reports no release identity.
            return payload
        payload["release_identity"] = {
            "schema_version": 1,
            "data_identity": {
                "expected": expected_identity(settings.immutable_data),
                "actual": actual,
            },
        }
        return payload

    @app.get("/")
    async def root() -> dict[str, Any]:
        """Service information."""
        return {
            "name": "mgi-link",
            "version": __version__,
            "data_source": "MGI bulk reports (informatics.jax.org) -> local SQLite index",
            "mcp_endpoint": settings.mcp_path,
            "docs": "/docs",
            "health": "/health",
        }

    return app


app = create_app()
