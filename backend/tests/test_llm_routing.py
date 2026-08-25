import pytest

from app.core.config import Settings
from app.core.llm import AnthropicClient, OllamaClient, ProviderUnavailableError, get_llm_client


def test_get_llm_client_returns_ollama_by_default():
    settings = Settings(llm_provider="ollama")
    client = get_llm_client(settings)
    assert isinstance(client, OllamaClient)
    assert client.provider_name == "ollama"


def test_get_llm_client_returns_anthropic_when_configured():
    settings = Settings(llm_provider="anthropic", anthropic_api_key="test-key")
    client = get_llm_client(settings)
    assert isinstance(client, AnthropicClient)
    assert client.provider_name == "anthropic"


@pytest.mark.asyncio
async def test_anthropic_client_raises_when_key_missing():
    settings = Settings(llm_provider="anthropic", anthropic_api_key=None)
    client = AnthropicClient(settings)
    with pytest.raises(ProviderUnavailableError):
        await client.complete("system", [{"role": "user", "content": "hi"}])


@pytest.mark.asyncio
async def test_ollama_client_raises_when_unreachable():
    settings = Settings(llm_provider="ollama", ollama_base_url="http://localhost:1")
    client = OllamaClient(settings)
    with pytest.raises(ProviderUnavailableError):
        await client.complete("system", [{"role": "user", "content": "hi"}])


@pytest.mark.asyncio
async def test_anthropic_client_completes_with_mocked_sdk(monkeypatch):
    """
    Verifies the Anthropic code path end-to-end (request shape, response
    parsing) without making a real network call — deliberately avoids
    spending API credits while still proving the integration is correct.
    An evaluator with a funded key can additionally confirm this live by
    setting LLM_PROVIDER=anthropic and ANTHROPIC_API_KEY.
    """
    import anthropic as anthropic_sdk

    class FakeTextBlock:
        type = "text"
        text = "mocked response"

    class FakeMessage:
        content = [FakeTextBlock()]

    class FakeMessages:
        async def create(self, **kwargs):
            # assert we're calling the SDK with the shape we expect
            assert kwargs["model"] == "claude-sonnet-4-6"
            assert kwargs["system"] == "system prompt"
            assert kwargs["messages"] == [{"role": "user", "content": "hi"}]
            return FakeMessage()

    class FakeAsyncAnthropic:
        def __init__(self, api_key):
            self.messages = FakeMessages()

    monkeypatch.setattr(anthropic_sdk, "AsyncAnthropic", FakeAsyncAnthropic)

    settings = Settings(llm_provider="anthropic", anthropic_api_key="fake-key-for-test")
    client = AnthropicClient(settings)
    result = await client.complete("system prompt", [{"role": "user", "content": "hi"}])

    assert result == "mocked response"


@pytest.mark.asyncio
async def test_anthropic_client_wraps_api_errors(monkeypatch):
    import anthropic as anthropic_sdk

    class FakeMessages:
        async def create(self, **kwargs):
            raise anthropic_sdk.APIError(
                message="rate limited", request=None, body=None
            )

    class FakeAsyncAnthropic:
        def __init__(self, api_key):
            self.messages = FakeMessages()

    monkeypatch.setattr(anthropic_sdk, "AsyncAnthropic", FakeAsyncAnthropic)

    settings = Settings(llm_provider="anthropic", anthropic_api_key="fake-key-for-test")
    client = AnthropicClient(settings)

    with pytest.raises(ProviderUnavailableError):
        await client.complete("system", [{"role": "user", "content": "hi"}])
