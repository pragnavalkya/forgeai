import json
from typing import Any
from cadtool_freecad.freecad.document_bridge import DocumentBridge

class SnapshotExporter:
    def __init__(self, bridge: DocumentBridge):
        self._bridge = bridge

    def export(self) -> dict:
        if not self._bridge.is_open():
            return {"document": None, "objects": []}
        doc = self._bridge.active_document
        return {
            "document": {"name": doc.Name},
            "objects": [self._export_object(obj) for obj in self._bridge.get_objects()],
        }

    def _export_object(self, obj) -> dict:
        result = {
            "name": obj.Name,
            "type": obj.TypeId,
            "label": obj.Label,
            "properties": {},
        }
        try:
            for prop in obj.PropertiesList:
                try:
                    result["properties"][prop] = self._serialize(getattr(obj, prop))
                except Exception:
                    pass
        except AttributeError:
            pass
        return result

    def _serialize(self, val) -> Any:
        if isinstance(val, (str, int, float, bool, type(None))):
            return val
        if hasattr(val, "x") and hasattr(val, "y") and hasattr(val, "z"):
            return {"x": val.x, "y": val.y, "z": val.z}
        return str(val)

    def to_json(self, max_chars: int = 50_000) -> str:
        data = json.dumps(self.export(), indent=2)
        if len(data) > max_chars:
            return data[:max_chars] + "\n... [snapshot truncated]"
        return data
