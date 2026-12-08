"""GET /history and DELETE /history/{id}."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.schemas.detection import HistoryItem, HistoryPage
from backend.services.history_service import delete_detection, get_history

router = APIRouter(tags=["history"])


@router.get("/history", response_model=HistoryPage)
def list_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> HistoryPage:
    total, records = get_history(db, page, page_size)
    items = [
        HistoryItem(
            id=r.id,
            original_filename=r.original_filename,
            verdict=r.verdict,
            ai_probability=r.ai_probability,
            human_probability=r.human_probability,
            confidence=r.confidence,
            model_used=r.model_used,
            processing_time_ms=r.processing_time_ms,
            thumbnail_url=f"/thumbnails/{r.thumbnail_filename}" if r.thumbnail_filename else None,
            created_at=r.created_at,
        )
        for r in records
    ]
    return HistoryPage(total=total, page=page, page_size=page_size, items=items)


@router.delete("/history/{record_id}")
def delete_history_item(record_id: str, db: Session = Depends(get_db)) -> dict:
    deleted = delete_detection(db, record_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Detection record not found.")
    return {"deleted": True, "id": record_id}
