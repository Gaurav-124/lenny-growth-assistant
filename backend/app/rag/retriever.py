from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.db.models import Transcript, TranscriptChunk
from app.rag.embeddings import EmbeddingProvider


class RetrievedChunk:
    def __init__(self, content: str, episode_title: str, episode_url: str | None,
                 start_offset: str | None, end_offset: str | None, similarity: float):
        self.content = content
        self.episode_title = episode_title
        self.episode_url = episode_url
        self.start_offset = start_offset
        self.end_offset = end_offset
        self.similarity = similarity

    def to_citation(self) -> dict:
        return {
            "episode_title": self.episode_title,
            "episode_url": self.episode_url,
            "start_offset": self.start_offset,
            "end_offset": self.end_offset,
            "similarity": round(self.similarity, 3),
        }


async def retrieve(
    db: AsyncSession, query: str, settings: Settings | None = None
) -> list[RetrievedChunk]:
    settings = settings or get_settings()
    embedder = EmbeddingProvider(settings)
    query_vector = embedder.embed_one(query)

    # cosine distance via pgvector's <=> operator; convert to similarity = 1 - distance
    stmt = (
        select(
            TranscriptChunk.content,
            TranscriptChunk.start_offset,
            TranscriptChunk.end_offset,
            Transcript.episode_title,
            Transcript.episode_url,
            TranscriptChunk.embedding.cosine_distance(query_vector).label("distance"),
        )
        .join(Transcript, Transcript.id == TranscriptChunk.transcript_id)
        .order_by("distance")
        .limit(settings.retrieval_top_k)
    )
    rows = (await db.execute(stmt)).all()

    results: list[RetrievedChunk] = []
    for content, start_offset, end_offset, episode_title, episode_url, distance in rows:
        similarity = 1 - float(distance)
        if similarity < settings.retrieval_min_similarity:
            continue
        results.append(
            RetrievedChunk(content, episode_title, episode_url, start_offset, end_offset, similarity)
        )
    return results
