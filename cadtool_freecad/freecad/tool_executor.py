import json
from cadtool_freecad.ai.types import ToolSchema, ToolResult
from cadtool_freecad.ai.tool_registry import ToolRegistry
from cadtool_freecad.freecad.document_bridge import DocumentBridge
from cadtool_freecad.freecad.snapshot_exporter import SnapshotExporter

def register_base_tools(registry: ToolRegistry, bridge: DocumentBridge, exporter: SnapshotExporter) -> None:
    def get_objects(_args: dict) -> ToolResult:
        objects = bridge.get_objects()
        if not objects:
            return ToolResult(tool_call_id="", content="No objects in document")
        lines = [f"{o.Name} ({o.TypeId}): {o.Label}" for o in objects]
        return ToolResult(tool_call_id="", content="\n".join(lines))

    def get_object_properties(args: dict) -> ToolResult:
        name = args.get("name", "")
        obj = bridge.get_object(name)
        if obj is None:
            return ToolResult(tool_call_id="", content=f"Object {name!r} not found", is_error=True)
        return ToolResult(tool_call_id="", content=json.dumps(exporter._export_object(obj), indent=2))

    def undo(_args: dict) -> ToolResult:
        bridge.undo()
        return ToolResult(tool_call_id="", content="Undo performed")

    def redo(_args: dict) -> ToolResult:
        bridge.redo()
        return ToolResult(tool_call_id="", content="Redo performed")

    _empty = {"type": "object", "properties": {}, "required": []}
    _name_param = {"type": "object", "properties": {"name": {"type": "string", "description": "Object name"}}, "required": ["name"]}

    registry.register(ToolSchema("get_objects", "List all objects in the active FreeCAD document", _empty), get_objects)
    registry.register(ToolSchema("get_object_properties", "Get all properties of a named FreeCAD object", _name_param), get_object_properties)
    registry.register(ToolSchema("undo", "Undo the last FreeCAD operation", _empty), undo)
    registry.register(ToolSchema("redo", "Redo the last undone FreeCAD operation", _empty), redo)
