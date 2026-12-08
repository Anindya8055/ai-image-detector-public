"""Pydantic request/response schemas for detection endpoints."""
from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, ConfigDict, Field


class ImageMetadata(BaseModel):
    width: int
    height: int
    format: str | None = None
    file_size_bytes: int
    camera_make: str | None = None
    camera_model: str | None = None
    software: str | None = None
    has_exif: bool = False
    compression_quality_estimate: float | None = None
    entropy: float | None = None
    exif_raw: dict = Field(default_factory=dict)
    ai_generator_signature: str | None = None
    editing_software_signature: str | None = None


class DetectionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    id: str
    ai_probability: float
    human_probability: float
    confidence: float
    verdict: str
    model_used: str
    processing_time_ms: float
    explanation: list[str]
    metadata: ImageMetadata
    thumbnail_url: str | None = None
    original_filename: str
    created_at: dt.datetime


class BatchDetectionResponse(BaseModel):
    batch_id: str
    total_images: int
    results: list[DetectionResponse]


class HistoryItem(BaseModel):
    id: str
    original_filename: str
    verdict: str
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    ai_probability: float
    human_probability: float
    confidence: float
    model_used: str
    processing_time_ms: float
    thumbnail_url: str | None = None
    created_at: dt.datetime


class HistoryPage(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[HistoryItem]


class HealthResponse(BaseModel):
    status: str
    hf_model_loaded: bool
    hf_model_name: str | None = None
    mode: str
    database_ok: bool
    active_models: list[str] = Field(default_factory=list)
