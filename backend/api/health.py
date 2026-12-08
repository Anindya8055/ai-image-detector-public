"""GET /health — basic health check, reports HF model load state."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.detectors.detector_manager import detector_manager
from backend.schemas.detection import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health(db: Session = Depends(get_db)) -> HealthResponse:
    hf_loaded, hf_name = detector_manager.hf_status()
    active_models = detector_manager.active_models()

    database_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        database_ok = False

    return HealthResponse(
        status="ok",
        hf_model_loaded=hf_loaded,
        hf_model_name=hf_name if hf_loaded else None,
        mode="+".join(active_models) if active_models else "none",
        database_ok=database_ok,
        active_models=active_models,
    )
