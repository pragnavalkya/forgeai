import sys
from tests.mocks.freecad_mock import install, make_document, make_object

fc_mock = install()

from cadtool_freecad.freecad.document_bridge import DocumentBridge
from cadtool_freecad.freecad.snapshot_exporter import SnapshotExporter
from cadtool_freecad.ai.tool_registry import ToolRegistry
from cadtool_freecad.freecad.tool_executor import register_base_tools

def _make_setup():
    doc = make_document()
    obj = make_object("Box1", type_id="Part::Box", label="Box")
    doc.Objects = [obj]
    doc.getObject = lambda name: obj if name == "Box1" else None
    fc_mock.ActiveDocument = doc
    bridge = DocumentBridge(fc_mock)
    exporter = SnapshotExporter(bridge)
    registry = ToolRegistry()
    register_base_tools(registry, bridge, exporter)
    return registry

def test_get_objects_tool_lists_objects():
    registry = _make_setup()
    result = registry.execute("get_objects", {})
    assert result.is_error is False
    assert "Box1" in result.content

def test_get_object_properties_tool():
    registry = _make_setup()
    result = registry.execute("get_object_properties", {"name": "Box1"})
    assert result.is_error is False
    assert "Box1" in result.content

def test_get_object_properties_missing_object():
    registry = _make_setup()
    result = registry.execute("get_object_properties", {"name": "Missing"})
    assert result.is_error is True

def test_undo_tool():
    registry = _make_setup()
    result = registry.execute("undo", {})
    assert result.is_error is False

def test_redo_tool():
    registry = _make_setup()
    result = registry.execute("redo", {})
    assert result.is_error is False
