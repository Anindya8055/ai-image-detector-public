"""Shared pytest fixtures: a real in-memory-ish test image and a TestClient using a temp DB."""
from __future__ import annotations

import io
import os
from pathlib import Path

import pytest

os.environ.setdefault("DATABASE_URL", "sqlite:///backend/database/test.db")


@pytest.fixture()
def sample_image_bytes() -> bytes:
    from PIL import Image
    import numpy as np

    rng = np.random.default_rng(42)
    arr = rng.integers(0, 255, size=(128, 128, 3), dtype="uint8")
    img = Image.fromarray(arr, mode="RGB")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    return buf.getvalue()


@pytest.fixture()
def sample_image():
    from PIL import Image
    import numpy as np

    rng = np.random.default_rng(7)
    arr = rng.integers(0, 255, size=(128, 128, 3), dtype="uint8")
    return Image.fromarray(arr, mode="RGB")


@pytest.fixture()
def client():
    from fastapi.testclient import TestClient
    from backend.main import app

    with TestClient(app) as c:
        yield c
