"""Initialize the SQLite database schema. Run as `python -m backend.database.init_db`."""
from __future__ import annotations

from backend.database import models  # noqa: F401  (import registers models on Base metadata)
from backend.database.db import Base, engine


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    print("Database initialized.")


if __name__ == "__main__":
    init_db()
