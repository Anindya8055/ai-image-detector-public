"""Central logging setup: writes rotating logs under backend/logs/."""
from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from backend.core.config import settings

_CONFIGURED = False


def _make_handler(path: Path, level: int) -> RotatingFileHandler:
    handler = RotatingFileHandler(path, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8")
    handler.setLevel(level)
    handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s"))
    return handler


def setup_logging() -> None:
    global _CONFIGURED
    if _CONFIGURED:
        return
    log_dir = settings.resolve(settings.LOG_DIR)
    log_dir.mkdir(parents=True, exist_ok=True)

    root = logging.getLogger()
    root.setLevel(logging.INFO)

    api_handler = _make_handler(log_dir / "api.log", logging.INFO)
    error_handler = _make_handler(log_dir / "errors.log", logging.ERROR)
    detector_handler = _make_handler(log_dir / "detector.log", logging.DEBUG)

    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(logging.Formatter("%(levelname)s | %(name)s | %(message)s"))

    root.addHandler(api_handler)
    root.addHandler(error_handler)
    root.addHandler(console)

    logging.getLogger("backend.detectors").addHandler(detector_handler)
    logging.getLogger("backend.services").addHandler(detector_handler)

    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    setup_logging()
    return logging.getLogger(name)
