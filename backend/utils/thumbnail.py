"""Thumbnail generation. Always strips EXIF from the saved thumbnail."""
from __future__ import annotations

from pathlib import Path

from PIL import Image

THUMBNAIL_SIZE = (320, 320)


def create_thumbnail(image: Image.Image, dest_path: Path) -> None:
    """Create an EXIF-stripped thumbnail JPEG at dest_path."""
    img = image.convert("RGB")
    img.thumbnail(THUMBNAIL_SIZE)
    # Re-create image from pixel data only, dropping any metadata (EXIF stripped).
    clean = Image.new("RGB", img.size)
    clean.putdata(list(img.getdata()))
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    clean.save(dest_path, format="JPEG", quality=85)
