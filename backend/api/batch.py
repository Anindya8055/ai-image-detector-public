"""POST /batch-detect — multi-image detection endpoint.

Processed synchronously in a loop for v1; structured so this could become a
background task queue (e.g. Celery/RQ) later without changing the response contract.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from backend.core.logging import get_logger
from backend.database.db import get_db
from backend.database.models import BatchJob
from backend.schemas.detection import BatchDetectionResponse, DetectionResponse
from backend.services.detection_pipeline import run_detection
from backend.services.image_validation import ImageValidationError

logger = get_logger(__name__)
router = APIRouter(tags=["batch"])


@router.post("/batch-detect", response_model=BatchDetectionResponse)
async def batch_detect(files: list[UploadFile] = File(...), db: Session = Depends(get_db)) -> BatchDetectionResponse:
    batch_job = BatchJob(total_images=len(files), status="processing")
    db.add(batch_job)
    db.commit()
    db.refresh(batch_job)

    results: list[DetectionResponse] = []
    for file in files:
        content = await file.read()
        try:
            result = run_detection(db, file.filename or "upload", content)
            record = db.get(type(batch_job).results.property.mapper.class_, result.id)
            if record is not None:
                record.batch_job_id = batch_job.id
                db.commit()
            results.append(result)
        except ImageValidationError as exc:
            logger.warning("Skipping invalid batch file '%s': %s", file.filename, exc)
        except Exception:  # noqa: BLE001
            logger.exception("Unexpected error processing batch file '%s'", file.filename)

    batch_job.status = "completed"
    db.commit()

    return BatchDetectionResponse(batch_id=batch_job.id, total_images=len(files), results=results)
