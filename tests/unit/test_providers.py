import inspect
from unittest.mock import patch
from cadtool_freecad.ai.providers.base import BaseProvider
from cadtool_freecad.ai.provider_router import build_provider
from cadtool_freecad.config.config import AppConfig, ProviderConfig

def test_base_provider_is_abstract():
    assert inspect.isabstract(BaseProvider)

def test_build_provider_claude():
    config = AppConfig(provider=ProviderConfig(name="claude", api_key="test"))
    with patch("cadtool_freecad.ai.providers.claude.anthropic"):
        provider = build_provider(config)
    from cadtool_freecad.ai.providers.claude import ClaudeProvider
    assert isinstance(provider, ClaudeProvider)

def test_build_provider_unknown_raises():
    config = AppConfig(provider=ProviderConfig(name="unknown"))
    try:
        build_provider(config)
        assert False, "should have raised"
    except ValueError as e:
        assert "unknown" in str(e).lower()

def test_claude_provider_chat_text_response():
    from unittest.mock import MagicMock, patch
    from cadtool_freecad.ai.providers.claude import ClaudeProvider
    from cadtool_freecad.ai.types import Message
    from cadtool_freecad.config.config import ProviderConfig

    config = ProviderConfig(name="claude", api_key="test-key", model="claude-haiku-4-5-20251001")

    text_block = MagicMock()
    text_block.type = "text"
    text_block.text = "I can help with that."

    mock_response = MagicMock()
    mock_response.content = [text_block]

    with patch("anthropic.Anthropic") as MockClient:
        MockClient.return_value.messages.create.return_value = mock_response
        provider = ClaudeProvider(config)
        response = provider.chat([Message(role="user", content="Hello")], [])

    assert response.content == "I can help with that."
    assert response.tool_calls == []

def test_claude_provider_chat_with_tool_call():
    from unittest.mock import MagicMock, patch
    from cadtool_freecad.ai.providers.claude import ClaudeProvider
    from cadtool_freecad.ai.types import Message
    from cadtool_freecad.config.config import ProviderConfig

    config = ProviderConfig(name="claude", api_key="test-key", model="claude-haiku-4-5-20251001")

    tool_block = MagicMock()
    tool_block.type = "tool_use"
    tool_block.id = "tc_001"
    tool_block.name = "get_objects"
    tool_block.input = {}

    mock_response = MagicMock()
    mock_response.content = [tool_block]

    with patch("anthropic.Anthropic") as MockClient:
        MockClient.return_value.messages.create.return_value = mock_response
        provider = ClaudeProvider(config)
        response = provider.chat([Message(role="user", content="list objects")], [])

    assert len(response.tool_calls) == 1
    assert response.tool_calls[0].name == "get_objects"
    assert response.tool_calls[0].id == "tc_001"

def test_openai_provider_chat_text_response():
    from unittest.mock import MagicMock, patch
    from cadtool_freecad.ai.providers.openai import OpenAIProvider
    from cadtool_freecad.ai.types import Message
    from cadtool_freecad.config.config import ProviderConfig

    config = ProviderConfig(name="openai", api_key="test-key", model="gpt-4o")

    mock_message = MagicMock()
    mock_message.content = "Here is the result."
    mock_message.tool_calls = None

    mock_choice = MagicMock()
    mock_choice.message = mock_message

    mock_response = MagicMock()
    mock_response.choices = [mock_choice]

    with patch("openai.OpenAI") as MockClient:
        MockClient.return_value.chat.completions.create.return_value = mock_response
        provider = OpenAIProvider(config)
        response = provider.chat([Message(role="user", content="Hello")], [])

    assert response.content == "Here is the result."
    assert response.tool_calls == []

def test_ollama_provider_chat_text_response():
    from unittest.mock import MagicMock, patch
    from cadtool_freecad.ai.providers.ollama import OllamaProvider
    from cadtool_freecad.ai.types import Message
    from cadtool_freecad.config.config import ProviderConfig

    config = ProviderConfig(name="ollama", model="llama3.2", base_url="http://localhost:11434")

    mock_resp = MagicMock()
    mock_resp.json.return_value = {"message": {"content": "Done.", "tool_calls": None}, "done": True}
    mock_resp.raise_for_status = MagicMock()

    with patch("requests.post", return_value=mock_resp):
        provider = OllamaProvider(config)
        response = provider.chat([Message(role="user", content="Hello")], [])

    assert response.content == "Done."
    assert response.tool_calls == []
