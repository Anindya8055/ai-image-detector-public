"""SQLAlchemy ORM models."""
from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database.db import Base


def _uuid() -> str:
    return uuid.uuid4().hex


class DetectionResult(Base):
    __tablename__ = "detection_results"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    batch_job_id: Mapped[str | None] = mapped_column(ForeignKey("batch_jobs.id"), nullable=True)

    original_filename: Mapped[str] = mapped_column(String(255))
    stored_filename: Mapped[str] = mapped_column(String(255))
    thumbnail_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)

    ai_probability: Mapped[float] = mapped_column(Float)
    human_probability: Mapped[float] = mapped_column(Float)
    confidence: Mapped[float] = mapped_column(Float)
    verdict: Mapped[str] = mapped_column(String(32))
    model_used: Mapped[str] = mapped_column(String(64))
    processing_time_ms: Mapped[float] = mapped_column(Float)

    explanation: Mapped[list] = mapped_column(JSON, default=list)
    image_metadata: Mapped[dict] = mapped_column(JSON, default=dict)

    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    width: Mapped[int] = mapped_column(Integer, default=0)
    height: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    batch_job: Mapped["BatchJob | None"] = relationship(back_populates="results")


class BatchJob(Base):
    __tablename__ = "batch_jobs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    total_images: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(32), default="completed")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    results: Mapped[list[DetectionResult]] = relationship(back_populates="batch_job")
