"""Persistence helpers for detection history."""
from __future__ import annotations

from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.core.config import settings
from backend.database.models import DetectionResult


def save_detection(db: Session, **fields) -> DetectionResult:
    record = DetectionResult(**fields)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def get_history(db: Session, page: int, page_size: int) -> tuple[int, list[DetectionResult]]:
    total = db.scalar(select(func.count()).select_from(DetectionResult)) or 0
    stmt = (
        select(DetectionResult)
        .order_by(DetectionResult.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    items = list(db.scalars(stmt).all())
    return total, items


def delete_detection(db: Session, record_id: str) -> bool:
    record = db.get(DetectionResult, record_id)
    if record is None:
        return False

    for filename, directory in (
        (record.stored_filename, settings.UPLOAD_DIR),
        (record.thumbnail_filename, settings.THUMBNAIL_DIR),
    ):
        if filename:
            path = settings.resolve(directory) / filename
            if path.exists():
                Path(path).unlink(missing_ok=True)

    db.delete(record)
    db.commit()
    return True
