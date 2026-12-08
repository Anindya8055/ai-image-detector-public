"""POST /detect — single-image detection endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from backend.core.logging import get_logger
from backend.database.db import get_db
from backend.schemas.detection import DetectionResponse
from backend.services.detection_pipeline import run_detection
from backend.services.image_validation import ImageValidationError

logger = get_logger(__name__)
router = APIRouter(tags=["detect"])


@router.post("/detect", response_model=DetectionResponse)
async def detect_image(file: UploadFile = File(...), db: Session = Depends(get_db)) -> DetectionResponse:
    content = await file.read()
    try:
        return run_detection(db, file.filename or "upload", content)
    except ImageValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected error during detection for '%s'", file.filename)
        raise HTTPException(status_code=500, detail="Internal error during detection.") from exc
