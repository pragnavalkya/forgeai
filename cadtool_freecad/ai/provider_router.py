from cadtool_freecad.ai.providers.base import BaseProvider
from cadtool_freecad.config.config import AppConfig

def build_provider(config: AppConfig) -> BaseProvider:
    name = config.provider.name
    if name == "claude":
        from cadtool_freecad.ai.providers.claude import ClaudeProvider
        return ClaudeProvider(config.provider)
    if name == "openai":
        from cadtool_freecad.ai.providers.openai import OpenAIProvider
        return OpenAIProvider(config.provider)
    if name == "ollama":
        from cadtool_freecad.ai.providers.ollama import OllamaProvider
        return OllamaProvider(config.provider)
    raise ValueError(f"Unknown provider: {name!r}. Valid values: claude, openai, ollama")
