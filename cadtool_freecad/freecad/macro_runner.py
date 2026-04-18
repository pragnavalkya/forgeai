import traceback
from cadtool_freecad.freecad.document_bridge import DocumentBridge
from cadtool_freecad.ai.types import ToolResult

class MacroRunner:
    def __init__(self, bridge: DocumentBridge, freecad_module=None):
        self._bridge = bridge
        if freecad_module is None:
            import FreeCAD
            freecad_module = FreeCAD
        self._fc = freecad_module

    def run(self, code: str) -> ToolResult:
        namespace: dict = {"FreeCAD": self._fc}
        try:
            import FreeCADGui
            namespace["FreeCADGui"] = FreeCADGui
        except ImportError:
            pass
        try:
            exec(compile(code, "<macro>", "exec"), namespace)
            if self._bridge.is_open():
                self._bridge.recompute()
            return ToolResult(tool_call_id="", content="Macro executed successfully")
        except Exception:
            if self._bridge.is_open():
                self._bridge.undo()
            return ToolResult(
                tool_call_id="",
                content=f"Macro error:\n{traceback.format_exc()}",
                is_error=True,
            )
