"""
Ingest transcripts from backend/data/raw/*.txt (or .md) into Postgres.

Usage:
    python scripts/ingest_transcripts.py

Each file should be named descriptively (used as the episode title if no
front-matter is present). Optional front-matter block at the top of a file:

    ---
    title: Episode Title
    url: https://...
    ---
    <transcript text>

Re-running is idempotent: files are skipped if their content checksum
already matches what's stored (tracked via transcripts.checksum).
"""
from __future__ import annotations

import asyncio
import hashlib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from sqlalchemy import select  # noqa: E402

from app.db.models import Transcript, TranscriptChunk  # noqa: E402
from app.db.session import AsyncSessionLocal  # noqa: E402
from app.rag.chunking import chunk_transcript  # noqa: E402
from app.rag.embeddings import EmbeddingProvider  # noqa: E402

RAW_DIR = Path(__file__).resolve().parent.parent / "backend" / "data" / "raw"
FRONT_MATTER_RE = re.compile(r"^---\n(.*?)\n---\n(.*)$", re.DOTALL)


def parse_file(path: Path) -> tuple[str, str | None, str]:
    raw = path.read_text(encoding="utf-8")
    match = FRONT_MATTER_RE.match(raw)
    if not match:
        return path.stem.replace("_", " ").replace("-", " ").title(), None, raw
    meta_block, body = match.groups()
    meta = dict(
        line.split(":", 1) for line in meta_block.splitlines() if ":" in line
    )
    title = meta.get("title", path.stem).strip()
    url = meta.get("url", "").strip() or None
    return title, url, body.strip()


async def ingest():
    if not RAW_DIR.exists():
        print(f"No raw transcript directory at {RAW_DIR}. Create it and add .txt/.md files.")
        return

    files = sorted([*RAW_DIR.glob("*.txt"), *RAW_DIR.glob("*.md")])
    if not files:
        print(f"No transcript files found in {RAW_DIR}.")
        return

    embedder = EmbeddingProvider()

    async with AsyncSessionLocal() as db:
        for path in files:
            title, url, body = parse_file(path)
            checksum = hashlib.sha256(body.encode("utf-8")).hexdigest()

            existing = (
                await db.execute(select(Transcript).where(Transcript.source_path == str(path)))
            ).scalar_one_or_none()
            if existing and existing.checksum == checksum:
                print(f"skip (unchanged): {path.name}")
                continue
            if existing:
                await db.delete(existing)
                await db.flush()

            transcript = Transcript(
                episode_title=title, episode_url=url, source_path=str(path), checksum=checksum
            )
            db.add(transcript)
            await db.flush()

            chunks = chunk_transcript(body)
            contents = [c["content"] for c in chunks]
            vectors = embedder.embed(contents)

            for chunk_data, vector in zip(chunks, vectors):
                db.add(
                    TranscriptChunk(
                        transcript_id=transcript.id,
                        chunk_index=chunk_data["chunk_index"],
                        content=chunk_data["content"],
                        embedding=vector,
                        start_offset=chunk_data["start_offset"],
                        end_offset=chunk_data["end_offset"],
                    )
                )

            await db.commit()
            print(f"ingested: {path.name} -> {len(chunks)} chunks")


if __name__ == "__main__":
    asyncio.run(ingest())
