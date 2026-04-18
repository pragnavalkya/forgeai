import json
import requests
from cadtool_freecad.ai.providers.base import BaseProvider
from cadtool_freecad.ai.types import Message, ToolSchema, Response, ToolCall
from cadtool_freecad.config.config import ProviderConfig

class OllamaProvider(BaseProvider):
    def __init__(self, config: ProviderConfig):
        self._base_url = (config.base_url or "http://localhost:11434").rstrip("/")
        self._model = config.model or "llama3.2"

    def _to_api_messages(self, messages: list[Message]) -> list[dict]:
        return [{"role": m.role, "content": m.content} for m in messages]

    def chat(self, messages: list[Message], tools: list[ToolSchema]) -> Response:
        payload: dict = {
            "model": self._model,
            "messages": self._to_api_messages(messages),
            "stream": False,
        }
        if tools:
            payload["tools"] = [
                {"type": "function", "function": {"name": t.name, "description": t.description, "parameters": t.parameters}}
                for t in tools
            ]
        resp = requests.post(f"{self._base_url}/api/chat", json=payload, timeout=120)
        resp.raise_for_status()
        data = resp.json()
        msg = data.get("message", {})
        tool_calls: list[ToolCall] = []
        for tc in msg.get("tool_calls") or []:
            fn = tc.get("function", {})
            tool_calls.append(ToolCall(
                id=tc.get("id", fn.get("name", "")),
                name=fn.get("name", ""),
                arguments=fn.get("arguments", {}),
            ))
        return Response(content=msg.get("content", ""), tool_calls=tool_calls)
