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
