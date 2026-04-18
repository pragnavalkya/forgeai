import json
import sys
from tests.mocks.freecad_mock import install, make_document, make_object

fc_mock = install()

from cadtool_freecad.freecad.document_bridge import DocumentBridge
from cadtool_freecad.freecad.snapshot_exporter import SnapshotExporter

def _make_bridge_with_doc(*objects):
    doc = make_document()
    doc.Objects = list(objects)
    fc_mock.ActiveDocument = doc
    return DocumentBridge(fc_mock)

def test_export_no_document():
    fc_mock.ActiveDocument = None
    bridge = DocumentBridge(fc_mock)
    exporter = SnapshotExporter(bridge)
    result = exporter.export()
    assert result["document"] is None
    assert result["objects"] == []

def test_export_with_objects():
    obj = make_object("Box1", type_id="Part::Box", label="My Box")
    bridge = _make_bridge_with_doc(obj)
    exporter = SnapshotExporter(bridge)
    result = exporter.export()
    assert result["document"]["name"] == "MockDoc"
    assert len(result["objects"]) == 1
    assert result["objects"][0]["name"] == "Box1"
    assert result["objects"][0]["type"] == "Part::Box"
    assert result["objects"][0]["label"] == "My Box"

def test_to_json_returns_string():
    obj = make_object("Sphere1")
    bridge = _make_bridge_with_doc(obj)
    exporter = SnapshotExporter(bridge)
    output = exporter.to_json()
    assert isinstance(output, str)
    assert "Sphere1" in output

def test_to_json_truncates_large_snapshot():
    obj = make_object("BigObj")
    bridge = _make_bridge_with_doc(obj)
    exporter = SnapshotExporter(bridge)
    output = exporter.to_json(max_chars=10)
    assert "[snapshot truncated]" in output
