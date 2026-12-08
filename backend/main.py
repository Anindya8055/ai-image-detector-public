"""FastAPI application factory for the AI Image Detector backend."""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.api import batch, detect, health, history
from backend.core.config import settings
from backend.core.logging import get_logger, setup_logging
from backend.core.rate_limit import RateLimitMiddleware
from backend.database.init_db import init_db

setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    init_db()
    logger.info("AI Image Detector API startup complete.")
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="AI Image Detector API",
        description="Local, offline-capable API for detecting AI-generated vs. human-photographed images.",
        version="1.0.0",
        lifespan=_lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RateLimitMiddleware)

    app.include_router(detect.router)
    app.include_router(batch.router)
    app.include_router(history.router)
    app.include_router(health.router)

    uploads_dir = settings.resolve(settings.UPLOAD_DIR)
    thumbs_dir = settings.resolve(settings.THUMBNAIL_DIR)
    uploads_dir.mkdir(parents=True, exist_ok=True)
    thumbs_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/uploads", StaticFiles(directory=str(uploads_dir)), name="uploads")
    app.mount("/thumbnails", StaticFiles(directory=str(thumbs_dir)), name="thumbnails")

    return app


app = create_app()
