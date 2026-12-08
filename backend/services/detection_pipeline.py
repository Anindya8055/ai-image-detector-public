"""Orchestrates the full single-image detection pipeline: validate -> preprocess ->
metadata -> detect -> explain -> persist -> respond."""
from __future__ import annotations

import time
from pathlib import Path

from PIL import Image
from sqlalchemy.orm import Session

from backend.core.config import settings
from backend.core.logging import get_logger
from backend.detectors.detector_manager import detector_manager
from backend.schemas.detection import DetectionResponse
from backend.services.explanation_service import build_explanation
from backend.services.history_service import save_detection
from backend.services.image_validation import validate_upload
from backend.services.metadata_extraction import extract_metadata
from backend.utils.file_utils import sanitize_filename, unique_stored_filename
from backend.utils.thumbnail import create_thumbnail

logger = get_logger(__name__)


def run_detection(db: Session, filename: str, content: bytes) -> DetectionResponse:
    start = time.perf_counter()

    safe_name = sanitize_filename(filename)
    image = validate_upload(safe_name, content)

    metadata = extract_metadata(image, content, len(content))

    stored_filename = unique_stored_filename(safe_name)
    upload_path = settings.resolve(settings.UPLOAD_DIR) / stored_filename
    upload_path.parent.mkdir(parents=True, exist_ok=True)
    with open(upload_path, "wb") as f:
        f.write(content)

    thumbnail_filename = stored_filename.rsplit(".", 1)[0] + "_thumb.jpg"
    thumbnail_path = settings.resolve(settings.THUMBNAIL_DIR) / thumbnail_filename
    try:
        create_thumbnail(image, thumbnail_path)
    except Exception as exc:  # noqa: BLE001
        logger.error("Thumbnail generation failed for %s: %s", safe_name, exc)
        thumbnail_filename = None

    result = detector_manager.run(
        image,
        ai_generator_signature=metadata.ai_generator_signature,
        editing_software_signature=metadata.editing_software_signature,
    )
    explanation = build_explanation(result.explanation, metadata)

    processing_time_ms = (time.perf_counter() - start) * 1000

    record = save_detection(
        db,
        original_filename=safe_name,
        stored_filename=stored_filename,
        thumbnail_filename=thumbnail_filename,
        ai_probability=result.ai_probability,
        human_probability=result.human_probability,
        confidence=result.confidence,
        verdict=result.verdict,
        model_used=result.model_used,
        processing_time_ms=processing_time_ms,
        explanation=explanation,
        image_metadata=metadata.model_dump(),
        file_size_bytes=len(content),
        width=image.width,
        height=image.height,
    )

    thumbnail_url = f"/thumbnails/{thumbnail_filename}" if thumbnail_filename else None

    return DetectionResponse(
        id=record.id,
        ai_probability=result.ai_probability,
        human_probability=result.human_probability,
        confidence=result.confidence,
        verdict=result.verdict,
        model_used=result.model_used,
        processing_time_ms=round(processing_time_ms, 2),
        explanation=explanation,
        metadata=metadata,
        thumbnail_url=thumbnail_url,
        original_filename=safe_name,
        created_at=record.created_at,
    )
