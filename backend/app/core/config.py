"""
Centralized application configuration.

The evaluator switches LLM providers purely through environment variables —
no application code changes required. See .env.example for the full list.
"""
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- App ---
    app_name: str = "The Lenny Growth Assistant"
    environment: Literal["local", "staging", "production"] = "local"
    log_level: str = "INFO"

    # --- Database ---
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/lenny"

    # --- LLM provider toggle (mandatory: must work with either) ---
    llm_provider: Literal["anthropic", "ollama"] = "ollama"
    llm_model: str = "llama3.1:8b"

    # --- Anthropic (cloud) ---
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-4-6"

    # --- Ollama (local, mandatory for demo) ---
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"

    # --- Embeddings ---
    # Defaults to a local sentence-transformers model so retrieval works with
    # zero cloud dependency; can be swapped to an Anthropic-compatible/OpenAI
    # embedding provider via this flag without code changes.
    embedding_provider: Literal["local", "anthropic"] = "local"
    embedding_model: str = "all-MiniLM-L6-v2"

    # --- Retrieval ---
    retrieval_top_k: int = 5
    retrieval_min_similarity: float = 0.25

    # --- CORS ---
    cors_allow_origins: str = "http://localhost:5173,http://localhost:3000"


@lru_cache
def get_settings() -> Settings:
    return Settings()
