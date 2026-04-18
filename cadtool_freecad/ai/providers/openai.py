import json
import openai
from cadtool_freecad.ai.providers.base import BaseProvider
from cadtool_freecad.ai.types import Message, ToolSchema, Response, ToolCall
from cadtool_freecad.config.config import ProviderConfig

class OpenAIProvider(BaseProvider):
    def __init__(self, config: ProviderConfig):
        self._client = openai.OpenAI(
            api_key=config.api_key or None,
            base_url=config.base_url or None,
        )
        self._model = config.model or "gpt-4o"

    def _to_api_messages(self, messages: list[Message]) -> list[dict]:
        result = []
        for m in messages:
            if m.tool_call_id:
                result.append({"role": "tool", "tool_call_id": m.tool_call_id, "content": m.content})
            elif m.tool_calls:
                result.append({
                    "role": "assistant",
                    "content": m.content,
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {"name": tc.name, "arguments": json.dumps(tc.arguments)},
                        }
                        for tc in m.tool_calls
                    ],
                })
            else:
                result.append({"role": m.role, "content": m.content})
        return result

    def chat(self, messages: list[Message], tools: list[ToolSchema]) -> Response:
        kwargs: dict = {"model": self._model, "messages": self._to_api_messages(messages)}
        if tools:
            kwargs["tools"] = [
                {"type": "function", "function": {"name": t.name, "description": t.description, "parameters": t.parameters}}
                for t in tools
            ]
        resp = self._client.chat.completions.create(**kwargs)
        msg = resp.choices[0].message
        tool_calls: list[ToolCall] = []
        if msg.tool_calls:
            for tc in msg.tool_calls:
                tool_calls.append(ToolCall(
                    id=tc.id,
                    name=tc.function.name,
                    arguments=json.loads(tc.function.arguments),
                ))
        return Response(content=msg.content or "", tool_calls=tool_calls)
