"""Builds human-readable explanation strings combining detector reasons and metadata signals."""
from __future__ import annotations

from backend.schemas.detection import ImageMetadata


def build_explanation(base_reasons: list[str], metadata: ImageMetadata) -> list[str]:
    reasons = list(base_reasons)

    if not metadata.has_exif:
        reasons.append("No EXIF metadata found in the image, which is common for AI-generated or edited images.")
    else:
        if metadata.camera_make or metadata.camera_model:
            cam = f"{metadata.camera_make or ''} {metadata.camera_model or ''}".strip()
            reasons.append(
                f"EXIF camera metadata present ({cam}), suggesting a real camera captured this image."
            )
        if metadata.software:
            reasons.append(f"EXIF software tag indicates processing by '{metadata.software}'.")

    if metadata.entropy is not None:
        if metadata.entropy < 4.0:
            reasons.append(f"Low image entropy ({metadata.entropy}), indicating unusually simple/smooth content.")
        elif metadata.entropy > 7.5:
            reasons.append(f"High image entropy ({metadata.entropy}), consistent with complex natural detail.")

    return reasons
