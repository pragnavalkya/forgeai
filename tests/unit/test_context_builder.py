from unittest.mock import MagicMock
from cadtool_freecad.ai.context_builder import ContextBuilder
from cadtool_freecad.ai.types import Message
from cadtool_freecad.config.config import AppConfig, ProviderConfig

def _make_builder(snapshot: str = '{"document": null, "objects": []}', stale: bool = True) -> ContextBuilder:
    exporter = MagicMock()
    exporter.to_json.return_value = snapshot
    listener = MagicMock()
    listener.is_stale.return_value = stale
    config = AppConfig(provider=ProviderConfig(context_limit=100_000))
    return ContextBuilder(exporter, listener, config)

def test_build_prepends_system_message():
    builder = _make_builder()
    history = [Message(role="user", content="hello")]
    messages = builder.build(history)
    assert messages[0].role == "system"
    assert "CADTool" in messages[0].content

def test_build_includes_snapshot_in_system():
    builder = _make_builder(snapshot='{"document": {"name": "MyDoc"}, "objects": []}')
    messages = builder.build([])
    assert "MyDoc" in messages[0].content

def test_build_preserves_history_order():
    builder = _make_builder()
    history = [
        Message(role="user", content="first"),
        Message(role="assistant", content="second"),
    ]
    messages = builder.build(history)
    assert messages[1].content == "first"
    assert messages[2].content == "second"

def test_snapshot_cached_when_not_stale():
    exporter = MagicMock()
    exporter.to_json.return_value = '{"document": null, "objects": []}'
    listener = MagicMock()
    listener.is_stale.return_value = False
    config = AppConfig()
    builder = ContextBuilder(exporter, listener, config)
    builder._cached_snapshot = "cached"
    messages = builder.build([])
    assert "cached" in messages[0].content
    exporter.to_json.assert_not_called()
