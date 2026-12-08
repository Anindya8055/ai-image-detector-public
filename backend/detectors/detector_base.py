"""Abstract interface all detectors must implement.

To add a new detector model: subclass BaseDetector, implement `name`, `is_available`,
and `predict`, then register an instance in DetectorManager (backend/detectors/detector_manager.py).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from PIL import Image


@dataclass
class DetectorPrediction:
    """Standardized output of any detector."""

    ai_probability: float  # 0..1
    confidence: float  # 0..1, how confident this detector is in its own prediction
    model_name: str
    reasons: list[str] = field(default_factory=list)


class BaseDetector(ABC):
    """All detectors (ML-based or heuristic) implement this interface."""

    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @abstractmethod
    def is_available(self) -> bool:
        """Whether this detector is ready to use (e.g. model loaded successfully)."""

    @abstractmethod
    def predict(self, image: Image.Image) -> DetectorPrediction:
        ...

    def applies(self, image: Image.Image) -> bool:
        """Whether this detector is relevant for this specific image (e.g. a face-only
        detector returns False for images with no detected face). Default: always applies."""
        return True
