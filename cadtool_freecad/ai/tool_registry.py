from dataclasses import dataclass
from typing import Any, Callable
from cadtool_freecad.ai.types import ToolSchema, ToolResult

@dataclass
class _ToolDefinition:
    schema: ToolSchema
    handler: Callable[[dict[str, Any]], ToolResult]

class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, _ToolDefinition] = {}

    def register(self, schema: ToolSchema, handler: Callable[[dict[str, Any]], ToolResult]) -> None:
        self._tools[schema.name] = _ToolDefinition(schema=schema, handler=handler)

    def schemas(self) -> list[ToolSchema]:
        return [t.schema for t in self._tools.values()]

    def execute(self, name: str, arguments: dict[str, Any]) -> ToolResult:
        if name not in self._tools:
            return ToolResult(tool_call_id="", content=f"Unknown tool: {name!r}", is_error=True)
        try:
            return self._tools[name].handler(arguments)
        except Exception as exc:
            return ToolResult(tool_call_id="", content=str(exc), is_error=True)

    def has(self, name: str) -> bool:
        return name in self._tools
