"""Image upload validation: extension, size, and real-content verification via Pillow."""
from __future__ import annotations

import io

from PIL import Image, UnidentifiedImageError

from backend.core.config import settings
from backend.core.logging import get_logger
from backend.utils.file_utils import extension_of

logger = get_logger(__name__)


class ImageValidationError(ValueError):
    """Raised when an uploaded file fails validation."""


def validate_upload(filename: str, content: bytes) -> Image.Image:
    """Validate extension, size and actual image content. Returns an opened PIL Image."""
    ext = extension_of(filename)
    if ext not in settings.allowed_extensions_list:
        raise ImageValidationError(
            f"Unsupported file extension '.{ext}'. Allowed: {', '.join(settings.allowed_extensions_list)}"
        )

    if len(content) == 0:
        raise ImageValidationError("Uploaded file is empty.")
    if len(content) > settings.max_upload_size_bytes:
        raise ImageValidationError(
            f"File too large ({len(content) / 1_048_576:.1f} MB). Max is {settings.MAX_UPLOAD_SIZE_MB} MB."
        )

    try:
        image = Image.open(io.BytesIO(content))
        image.verify()  # verify does not fully decode; re-open to actually use it
        image = Image.open(io.BytesIO(content))
        image.load()
    except (UnidentifiedImageError, OSError) as exc:
        logger.warning("Rejected non-image upload '%s': %s", filename, exc)
        raise ImageValidationError("File content is not a valid image.") from exc

    return image
