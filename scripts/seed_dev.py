#!/usr/bin/env python3
"""
Dev seed script (async SQLAlchemy)

Creates:
- 1 Case
- 2–3 Evidence linked to the Case
- 1 Storyboard linked to the Case
- 1 Render stub (status='queued') linked to the Storyboard

Assumptions:
- Models: Case, Evidence, Storyboard, Render live in services/shared/models/database_models.py
- IDs are UUID (server-side or client-side)
- Alembic migrations already applied
- DATABASE_URL is set; script will adapt sync URL to async if needed

Run:
  export DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/storyboard
  python scripts/seed_dev.py

Notes:
- If model class names differ, update the imports below.
"""

import asyncio
import os
import uuid
from datetime import datetime, timezone
from typing import Tuple

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

# --- Import your ORM models (adjust names/paths if needed) ---
from services.shared.models.database_models import Case, Evidence, Storyboard, Render  # type: ignore


def _to_asyncpg_url(url: str) -> str:
    """Convert common Postgres URLs to asyncpg variant if needed."""
    if url.startswith("postgresql+asyncpg://"):
        return url
    if url.startswith("postgresql+psycopg2://") or url.startswith("postgresql+psycopg://"):
        return url.replace("postgresql+psycopg2://", "postgresql+asyncpg://").replace(
            "postgresql+psycopg://", "postgresql+asyncpg://"
        )
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+asyncpg://")
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+asyncpg://")
    # Fallback: assume user already provided an async driver
    return url


def _now_utc():
    return datetime.now(timezone.utc)


async def _seed(session: AsyncSession) -> Tuple[uuid.UUID, uuid.UUID, uuid.UUID, uuid.UUID]:
    created_by = "seed@local"
    case_id = uuid.uuid4()
    sb_id = uuid.uuid4()
    render_id = uuid.uuid4()

    case = Case(
        id=case_id,
        title="Seed Case: Example v. Example",
        status="open",
        created_by=created_by,
        created_at=_now_utc(),
    )
    session.add(case)

    # Evidence
    ev1 = Evidence(
        id=uuid.uuid4(),
        case_id=case_id,
        file_name="police_report.pdf",
        file_type="application/pdf",
        status="ingested",
        storage_key=f"evidence/{case_id}/police_report.pdf",
    )
    ev2 = Evidence(
        id=uuid.uuid4(),
        case_id=case_id,
        file_name="911_call.mp3",
        file_type="audio/mpeg",
        status="ingested",
        storage_key=f"evidence/{case_id}/911_call.mp3",
    )
    # Optional third record—uncomment if you want 3
    # ev3 = Evidence(
    #     id=uuid.uuid4(),
    #     case_id=case_id,
    #     file_name="security_cam.mp4",
    #     file_type="video/mp4",
    #     status="ingested",
    #     storage_key=f"evidence/{case_id}/security_cam.mp4",
    # )
    session.add_all([ev1, ev2])

    # Storyboard
    storyboard = Storyboard(
        id=sb_id,
        case_id=case_id,
        title="Seed Storyboard",
        status="draft",
        content={"scenes": [], "notes": "Seeded storyboard"},  # if JSONB; adjust if TEXT
    )
    session.add(storyboard)

    # Render stub
    render = Render(
        id=render_id,
        storyboard_id=sb_id,
        status="queued",
        output_path=None,
    )
    session.add(render)

    await session.commit()
    return case_id, sb_id, render_id, ev1.id


async def main():
    db_url = os.getenv("DATABASE_URL", "postgresql+asyncpg://user:pass@localhost:5432/storyboard")
    async_url = _to_asyncpg_url(db_url)

    engine = create_async_engine(async_url, echo=False, future=True)
    AsyncSessionLocal = sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

    async with AsyncSessionLocal() as session:
        case_id, sb_id, render_id, sample_evidence_id = await _seed(session)

    print("✅ Seed complete")
    print(f"  Case ID:       {case_id}")
    print(f"  Storyboard ID: {sb_id}")
    print(f"  Render ID:     {render_id}")
    print(f"  Evidence ID:   {sample_evidence_id}")


if __name__ == "__main__":
    asyncio.run(main())
