import anthropic
from cadtool_freecad.ai.providers.base import BaseProvider
from cadtool_freecad.ai.types import Message, ToolSchema, Response
from cadtool_freecad.config.config import ProviderConfig

class ClaudeProvider(BaseProvider):
    def __init__(self, config: ProviderConfig):
        self._client = anthropic.Anthropic(api_key=config.api_key or None)
        self._model = config.model or "claude-sonnet-4-6"

    def chat(self, messages: list[Message], tools: list[ToolSchema]) -> Response:
        raise NotImplementedError("Implemented in Task 10")
