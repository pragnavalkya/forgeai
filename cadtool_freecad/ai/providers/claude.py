import anthropic
from cadtool_freecad.ai.providers.base import BaseProvider
from cadtool_freecad.ai.types import Message, ToolSchema, Response, ToolCall
from cadtool_freecad.config.config import ProviderConfig

class ClaudeProvider(BaseProvider):
    def __init__(self, config: ProviderConfig):
        self._client = anthropic.Anthropic(api_key=config.api_key or None)
        self._model = config.model or "claude-sonnet-4-6"

    def chat(self, messages: list[Message], tools: list[ToolSchema]) -> Response:
        system = next((m.content for m in messages if m.role == "system"), "")
        api_messages = [
            {"role": m.role, "content": m.content}
            for m in messages
            if m.role != "system"
        ]
        kwargs: dict = {
            "model": self._model,
            "max_tokens": 4096,
            "messages": api_messages,
        }
        if system:
            kwargs["system"] = system
        if tools:
            kwargs["tools"] = [
                {"name": t.name, "description": t.description, "input_schema": t.parameters}
                for t in tools
            ]
        resp = self._client.messages.create(**kwargs)
        content = ""
        tool_calls: list[ToolCall] = []
        for block in resp.content:
            if block.type == "text":
                content += block.text
            elif block.type == "tool_use":
                tool_calls.append(ToolCall(id=block.id, name=block.name, arguments=block.input))
        return Response(content=content, tool_calls=tool_calls)
