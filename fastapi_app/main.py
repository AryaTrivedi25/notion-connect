"""
fastapi_app/main.py

FastAPI application entrypoint.

Run with:
    uvicorn fastapi_app.main:app --reload --port 8001
"""
import logging
import sys
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from fastapi_app.routes import oauth as oauth_router
from fastapi_app.routes import notion as notion_router
from shared.config import get_settings
from shared.logging_config import configure_logging


# ── Lifespan (startup/shutdown) ───────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    settings = get_settings()
    configure_logging(
        level="DEBUG" if settings.django_debug else "INFO",
        service_name="fastapi-notion-oauth",
    )
    logger = logging.getLogger(__name__)
    logger.info(
        "FastAPI Notion OAuth service starting",
        extra={"nango_base_url": settings.nango_base_url},
    )
    yield
    logger.info("FastAPI Notion OAuth service shutting down")


# ── App factory ───────────────────────────────────────────────────────────────

def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="Notion Integration — OAuth Layer",
        description=(
            "Handles OAuth callback, Nango token retrieval, and Notion token validation. "
            "Access tokens are NEVER exposed via the API."
        ),
        version="0.1.0",
        lifespan=lifespan,
        # Disable docs in production by setting DJANGO_DEBUG=False
        docs_url="/docs" if settings.django_debug else None,
        redoc_url="/redoc" if settings.django_debug else None,
    )

    # ── CORS ──────────────────────────────────────────────────────────────────
    # Tighten origins when adding the Next.js frontend
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000"] if settings.django_debug else [],
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    # ── Routers ───────────────────────────────────────────────────────────────
    app.include_router(oauth_router.router)
    app.include_router(notion_router.router)

    # ── Health check ──────────────────────────────────────────────────────────
    @app.get("/health", tags=["meta"], summary="Health check")
    async def health() -> dict:
        return {"status": "ok", "service": "notion-oauth"}

    return app


app = create_app()
