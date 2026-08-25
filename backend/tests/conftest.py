import pytest


@pytest.fixture
def fake_settings(monkeypatch):
    """Point at an isolated test DB / disable real network calls where relevant."""
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://localhost:11434")
    from app.core.config import get_settings

    get_settings.cache_clear()
    yield get_settings()
    get_settings.cache_clear()
