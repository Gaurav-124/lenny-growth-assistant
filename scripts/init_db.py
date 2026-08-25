"""
Create the pgvector extension and all tables. For this demo's scope we use
`Base.metadata.create_all` rather than full Alembic migration history —
documented as a follow-on for production use (see README "Extending").

Usage:
    python scripts/init_db.py
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from sqlalchemy import text  # noqa: E402

from app.db.models import Base  # noqa: E402
from app.db.session import engine  # noqa: E402


async def init_db():
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)
    print("Database initialized: pgvector extension + tables created.")


if __name__ == "__main__":
    asyncio.run(init_db())
