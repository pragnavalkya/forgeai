"""Minimal FreeCAD mock for unit tests — no FreeCAD install required."""
from unittest.mock import MagicMock
import sys


def install() -> MagicMock:
    """Install mock FreeCAD modules into sys.modules. Returns the FreeCAD mock."""
    freecad = MagicMock()
    freecad.ActiveDocument = None
    sys.modules.setdefault("FreeCAD", freecad)
    sys.modules.setdefault("FreeCADGui", MagicMock())
    sys.modules.setdefault("Part", MagicMock())
    sys.modules.setdefault("Sketcher", MagicMock())
    return freecad


def make_document(name: str = "MockDoc") -> MagicMock:
    doc = MagicMock()
    doc.Name = name
    doc.Objects = []
    return doc


def make_object(
    name: str = "Box", type_id: str = "Part::Box", label: str = "Box", **props
) -> MagicMock:
    obj = MagicMock()
    obj.Name = name
    obj.TypeId = type_id
    obj.Label = label
    obj.PropertiesList = list(props.keys())
    for k, v in props.items():
        setattr(obj, k, v)
    return obj
