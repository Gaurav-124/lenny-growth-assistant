"""
Embedding provider. Defaults to a local sentence-transformers model so
retrieval works even with zero cloud API keys configured — only generation
(chat) requires picking a provider via LLM_PROVIDER.
"""
from __future__ import annotations

from functools import lru_cache

from app.core.config import Settings, get_settings


@lru_cache
def _local_model(model_name: str):
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(model_name)


class EmbeddingProvider:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()

    def embed(self, texts: list[str]) -> list[list[float]]:
        if self.settings.embedding_provider == "local":
            model = _local_model(self.settings.embedding_model)
            return model.encode(texts, normalize_embeddings=True).tolist()
        raise NotImplementedError(
            "Cloud embedding provider not wired up in this demo — set EMBEDDING_PROVIDER=local."
        )

    def embed_one(self, text: str) -> list[float]:
        return self.embed([text])[0]
