from typing import Iterator
from cadtool_freecad.ai.types import Message, Delta, ToolCall, ToolResult
from cadtool_freecad.ai.message_history import MessageHistory
from cadtool_freecad.ai.context_builder import ContextBuilder
from cadtool_freecad.ai.tool_registry import ToolRegistry
from cadtool_freecad.ai.provider_router import build_provider
from cadtool_freecad.config.config import AppConfig

class ConversationManager:
    def __init__(self, config: AppConfig, context_builder: ContextBuilder, registry: ToolRegistry):
        self._provider = build_provider(config)
        self._context_builder = context_builder
        self._registry = registry
        self._history = MessageHistory()

    @property
    def history(self) -> MessageHistory:
        return self._history

    def send(self, user_text: str) -> Iterator[Delta]:
        self._history.append(Message(role="user", content=user_text))
        messages = self._context_builder.build(self._history.all())
        response = self._provider.chat(messages, self._registry.schemas())

        if response.tool_calls:
            self._history.append(Message(role="assistant", content=response.content, tool_calls=response.tool_calls))
            yield from self._handle_tool_calls(response.tool_calls)
        else:
            self._history.append(Message(role="assistant", content=response.content))
            for char in response.content:
                yield Delta(content=char)
            yield Delta(is_final=True)

    def _handle_tool_calls(self, tool_calls: list[ToolCall]) -> Iterator[Delta]:
        for tc in tool_calls:
            result = self._registry.execute(tc.name, tc.arguments)
            result.tool_call_id = tc.id
            self._history.append(Message(role="tool", content=result.content, tool_call_id=tc.id))

        messages = self._context_builder.build(self._history.all())
        response = self._provider.chat(messages, self._registry.schemas())
        self._history.append(Message(role="assistant", content=response.content))

        for char in response.content:
            yield Delta(content=char)
        yield Delta(is_final=True)
