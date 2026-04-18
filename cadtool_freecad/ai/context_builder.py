from cadtool_freecad.ai.types import Message
from cadtool_freecad.freecad.snapshot_exporter import SnapshotExporter
from cadtool_freecad.freecad.event_listener import EventListener
from cadtool_freecad.config.config import AppConfig

_SYSTEM_PROMPT = """You are CADTool, an AI assistant embedded in FreeCAD. You help users design parts and assemblies using natural language.

You have access to tools to read the current document state and execute FreeCAD operations. When asked to modify the model, prefer structured tool calls. Use run_macro only for operations not covered by the available tools.

The current FreeCAD document snapshot is provided below. If the snapshot is marked as truncated, the document is large — ask the user if they want to focus on a specific part."""

class ContextBuilder:
    def __init__(self, exporter: SnapshotExporter, listener: EventListener, config: AppConfig):
        self._exporter = exporter
        self._listener = listener
        self._config = config
        self._cached_snapshot: str | None = None

    def build(self, history: list[Message]) -> list[Message]:
        snapshot = self._get_snapshot()
        system_content = f"{_SYSTEM_PROMPT}\n\n## Current Document\n\n```json\n{snapshot}\n```"
        return [Message(role="system", content=system_content)] + history

    def _get_snapshot(self) -> str:
        if self._listener.is_stale() or self._cached_snapshot is None:
            self._cached_snapshot = self._exporter.to_json(
                max_chars=self._config.provider.context_limit // 4
            )
            self._listener.mark_fresh()
        return self._cached_snapshot
