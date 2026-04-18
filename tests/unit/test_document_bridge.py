import sys
from tests.mocks.freecad_mock import install, make_document, make_object

fc_mock = install()

from cadtool_freecad.freecad.document_bridge import DocumentBridge

def test_is_open_false_when_no_document():
    fc_mock.ActiveDocument = None
    bridge = DocumentBridge(fc_mock)
    assert bridge.is_open() is False

def test_is_open_true_when_document_exists():
    fc_mock.ActiveDocument = make_document()
    bridge = DocumentBridge(fc_mock)
    assert bridge.is_open() is True

def test_get_objects_returns_empty_when_no_document():
    fc_mock.ActiveDocument = None
    bridge = DocumentBridge(fc_mock)
    assert bridge.get_objects() == []

def test_get_objects_returns_document_objects():
    doc = make_document()
    obj1 = make_object("Box1")
    obj2 = make_object("Sphere1", type_id="Part::Sphere")
    doc.Objects = [obj1, obj2]
    fc_mock.ActiveDocument = doc
    bridge = DocumentBridge(fc_mock)
    objects = bridge.get_objects()
    assert len(objects) == 2

def test_get_object_by_name():
    doc = make_document()
    obj = make_object("Cylinder1")
    doc.getObject = lambda name: obj if name == "Cylinder1" else None
    fc_mock.ActiveDocument = doc
    bridge = DocumentBridge(fc_mock)
    assert bridge.get_object("Cylinder1") is obj
    assert bridge.get_object("NotHere") is None

def test_undo_called_on_document():
    doc = make_document()
    fc_mock.ActiveDocument = doc
    bridge = DocumentBridge(fc_mock)
    bridge.undo()
    doc.undo.assert_called_once()
