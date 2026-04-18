import sys
from unittest.mock import MagicMock
from tests.mocks.freecad_mock import install, make_document

fc_mock = install()

from cadtool_freecad.freecad.document_bridge import DocumentBridge
from cadtool_freecad.freecad.macro_runner import MacroRunner

def _make_runner():
    doc = make_document()
    fc_mock.ActiveDocument = doc
    bridge = DocumentBridge(fc_mock)
    return MacroRunner(bridge, freecad_module=fc_mock), doc

def test_successful_macro():
    runner, _ = _make_runner()
    result = runner.run("x = 1 + 1")
    assert result.is_error is False
    assert "success" in result.content.lower()

def test_failing_macro_returns_error():
    runner, _ = _make_runner()
    result = runner.run("raise ValueError('test error')")
    assert result.is_error is True
    assert "test error" in result.content

def test_failing_macro_calls_undo():
    runner, doc = _make_runner()
    runner.run("raise RuntimeError('oops')")
    doc.undo.assert_called_once()

def test_macro_has_freecad_in_namespace():
    runner, _ = _make_runner()
    result = runner.run("assert FreeCAD is not None")
    assert result.is_error is False
