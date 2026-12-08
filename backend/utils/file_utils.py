"""Filename sanitization and file-size helpers."""
from __future__ import annotations

import re
import uuid
from pathlib import Path

_SAFE_CHARS = re.compile(r"[^A-Za-z0-9_.-]")


def sanitize_filename(filename: str) -> str:
    """Strip directory components and unsafe characters, keep extension."""
    name = Path(filename).name
    name = _SAFE_CHARS.sub("_", name)
    if not name or name in {".", ".."}:
        name = "upload"
    return name


def unique_stored_filename(original_filename: str) -> str:
    ext = Path(sanitize_filename(original_filename)).suffix.lower()
    return f"{uuid.uuid4().hex}{ext}"


def is_size_within_limit(size_bytes: int, max_bytes: int) -> bool:
    return 0 < size_bytes <= max_bytes


def extension_of(filename: str) -> str:
    return Path(filename).suffix.lower().lstrip(".")
