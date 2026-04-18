# CADTool FreeCAD — Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the standalone Python application scaffold, FreeCAD integration layer, pluggable AI provider system, and conversational UI (docked panel + command palette) that all future CADTool sub-projects will build on.

**Architecture:** A single Python process imports FreeCAD as a library and presents a PySide6 Qt window with FreeCAD's 3D viewport embedded alongside a docked AI chat panel. The AI layer uses a pluggable provider interface (Claude, OpenAI, Ollama) and communicates with FreeCAD via structured tool calls with a Python macro fallback.

**Tech Stack:** Python 3.11+, PySide6 (Qt6), FreeCAD Python API, anthropic SDK, openai SDK, requests (Ollama), pytest, tomllib (stdlib)

---

## File Map

```
cadtool_freecad/
  __init__.py
  app/
    __init__.py
    main.py                   # entry point — FreeCAD check, wires all components, launches MainWindow
    main_window.py            # top-level QMainWindow — viewport + dock layout + Ctrl+K shortcut
    chat_panel.py             # docked QWidget — message history, streaming text, input box
    command_palette.py        # floating QWidget — single-line quick command, auto-dismiss
    status_bar.py             # QStatusBar subclass — AI state indicator (thinking / message / error)
  ai/
    __init__.py
    types.py                  # shared dataclasses: Message, ToolCall, ToolResult, ToolSchema, Response, Delta
    message_history.py        # in-memory message store with JSON persistence
    tool_registry.py          # registers tool schemas + handlers; executes tool calls by name
    context_builder.py        # assembles system prompt + FreeCAD snapshot before each AI call
    conversation_manager.py   # coordinates a full turn: context → AI → tools → response → history
    provider_router.py        # factory: reads config and returns the correct BaseProvider
    providers/
      __init__.py
      base.py                 # abstract BaseProvider interface
      claude.py               # Anthropic SDK implementation
      openai.py               # OpenAI SDK implementation
      ollama.py               # Ollama HTTP API implementation
  freecad/
    __init__.py
    document_bridge.py        # safe accessor for FreeCAD.ActiveDocument
    snapshot_exporter.py      # serializes FreeCAD document tree to JSON
    event_listener.py         # marks snapshot stale on FreeCAD document change
    tool_executor.py          # registers base FreeCAD tools (get_objects, get_properties, undo, redo)
    macro_runner.py           # executes AI-generated Python macros; rolls back on error
  config/
    __init__.py
    config.py                 # loads ~/.cadtool/config.toml; returns AppConfig dataclass
tests/
  __init__.py
  mocks/
    __init__.py
    freecad_mock.py           # installs mock FreeCAD modules into sys.modules for unit tests
  unit/
    __init__.py
    test_config.py
    test_types.py
    test_message_history.py
    test_document_bridge.py
    test_snapshot_exporter.py
    test_event_listener.py
    test_tool_registry.py
    test_context_builder.py
    test_conversation_manager.py
    test_providers.py
  integration/
    __init__.py
    test_tool_executor.py     # requires real FreeCAD; skipped in CI without it
    test_macro_runner.py
pyproject.toml
```

---

### Task 1: Project scaffold

**Files:**
- Create: `pyproject.toml`
- Create: all `__init__.py` files listed in the file map
- Create: `cadtool_freecad/app/__init__.py`, `cadtool_freecad/ai/__init__.py`, etc.

- [ ] **Step 1: Create pyproject.toml**

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.backends.legacy:build"

[project]
name = "cadtool-freecad"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "PySide6>=6.7",
    "anthropic>=0.40",
    "openai>=1.50",
    "requests>=2.31",
]

[project.scripts]
cadtool = "cadtool_freecad.app.main:main"

[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]

[tool.setuptools.packages.find]
where = ["."]
include = ["cadtool_freecad*"]
```

- [ ] **Step 2: Create directory structure and empty `__init__.py` files**

```bash
mkdir -p cadtool_freecad/app cadtool_freecad/ai/providers cadtool_freecad/freecad cadtool_freecad/config
mkdir -p tests/mocks tests/unit tests/integration
touch cadtool_freecad/__init__.py cadtool_freecad/app/__init__.py
touch cadtool_freecad/ai/__init__.py cadtool_freecad/ai/providers/__init__.py
touch cadtool_freecad/freecad/__init__.py cadtool_freecad/config/__init__.py
touch tests/__init__.py tests/mocks/__init__.py tests/unit/__init__.py tests/integration/__init__.py
```

- [ ] **Step 3: Install the package in editable mode**

```bash
pip install -e ".[dev]" 2>/dev/null || pip install -e .
```

Expected: package installs without errors.

- [ ] **Step 4: Verify pytest can discover tests (no tests yet — just check discovery)**

```bash
pytest --collect-only
```

Expected: `no tests ran` or empty collection — no errors.

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml cadtool_freecad/ tests/
git commit -m "chore: project scaffold — directory structure and pyproject.toml"
```

---

### Task 2: Config system

**Files:**
- Create: `cadtool_freecad/config/config.py`
- Create: `tests/unit/test_config.py`

- [ ] **Step 1: Write failing test**

```python
# tests/unit/test_config.py
import tomllib
from pathlib import Path
from unittest.mock import patch, mock_open
from cadtool_freecad.config.config import load_config, AppConfig, ProviderConfig

def test_load_config_returns_default_when_no_file():
    with patch("pathlib.Path.exists", return_value=False):
        config = load_config()
    assert isinstance(config, AppConfig)
    assert config.provider.name == "claude"
    assert config.provider.model == "claude-sonnet-4-6"

def test_load_config_reads_toml():
    toml_content = b'[provider]\nname = "openai"\nmodel = "gpt-4o"\napi_key = "sk-test"'
    with patch("pathlib.Path.exists", return_value=True):
        with patch("builtins.open", mock_open(read_data=toml_content)):
            config = load_config()
    assert config.provider.name == "openai"
    assert config.provider.model == "gpt-4o"
    assert config.provider.api_key == "sk-test"

def test_provider_config_has_context_limit():
    config = load_config.__wrapped__() if hasattr(load_config, "__wrapped__") else None
    cfg = ProviderConfig(name="claude")
    assert cfg.context_limit == 100_000
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/unit/test_config.py -v
```

Expected: `ModuleNotFoundError` or `ImportError` — `config.py` doesn't exist yet.

- [ ] **Step 3: Implement config.py**

```python
# cadtool_freecad/config/config.py
import tomllib
from pathlib import Path
from dataclasses import dataclass, field

@dataclass
class ProviderConfig:
    name: str = "claude"
    api_key: str = ""
    model: str = "claude-sonnet-4-6"
    base_url: str = ""
    context_limit: int = 100_000

@dataclass
class AppConfig:
    provider: ProviderConfig = field(default_factory=ProviderConfig)

def load_config() -> AppConfig:
    config_path = Path.home() / ".cadtool" / "config.toml"
    if not config_path.exists():
        return AppConfig()
    with open(config_path, "rb") as f:
        data = tomllib.load(f)
    p = data.get("provider", {})
    return AppConfig(
        provider=ProviderConfig(
            name=p.get("name", "claude"),
            api_key=p.get("api_key", ""),
            model=p.get("model", "claude-sonnet-4-6"),
            base_url=p.get("base_url", ""),
            context_limit=p.get("context_limit", 100_000),
        )
    )
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/unit/test_config.py -v
```

Expected: all 2 tests PASS (the third test is malformed — remove `test_provider_config_has_context_limit` or fix it):

Replace `test_provider_config_has_context_limit` with:
```python
def test_provider_config_default_context_limit():
    cfg = ProviderConfig(name="claude")
    assert cfg.context_limit == 100_000
```

Run again: all 3 PASS.

- [ ] **Step 5: Commit**

```bash
git add cadtool_freecad/config/config.py tests/unit/test_config.py
git commit -m "feat: config system — load AppConfig from ~/.cadtool/config.toml"
```

---

### Task 3: Shared AI types

**Files:**
- Create: `cadtool_freecad/ai/types.py`
- Create: `tests/unit/test_types.py`

- [ ] **Step 1: Write failing test**

```python
# tests/unit/test_types.py
from cadtool_freecad.ai.types import Message, ToolCall, ToolResult, ToolSchema, Response, Delta

def test_message_construction():
    m = Message(role="user", content="hello")
    assert m.role == "user"
    assert m.content == "hello"
    assert m.tool_call_id is None
    assert m.tool_calls is None

def test_tool_result_is_mutable():
    r = ToolResult(tool_call_id="", content="ok")
    r.tool_call_id = "abc"
    assert r.tool_call_id == "abc"

def test_response_default_tool_calls():
    r = Response(content="hi")
    assert r.tool_calls == []

def test_delta_defaults():
    d = Delta()
    assert d.content == ""
    assert d.is_final is False
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/unit/test_types.py -v
```

Expected: `ImportError` — `types.py` doesn't exist yet.

- [ ] **Step 3: Implement types.py**

```python
# cadtool_freecad/ai/types.py
from dataclasses import dataclass, field
from typing import Any

@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]

@dataclass
class ToolResult:
    tool_call_id: str
    content: str
    is_error: bool = False

@dataclass
class ToolSchema:
    name: str
    description: str
    parameters: dict[str, Any]

@dataclass
class Message:
    role: str
    content: str
    tool_call_id: str | None = None
    tool_calls: list[ToolCall] | None = None

@dataclass
class Response:
    content: str
    tool_calls: list[ToolCall] = field(default_factory=list)

@dataclass
class Delta:
    content: str = ""
    is_final: bool = False
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/unit/test_types.py -v
```

Expected: all 4 PASS.

- [ ] **Step 5: Commit**

```bash
git add cadtool_freecad/ai/types.py tests/unit/test_types.py
git commit -m "feat: shared AI types — Message, ToolCall, ToolResult, ToolSchema, Response, Delta"
```

---

### Task 4: MessageHistory

**Files:**
- Create: `cadtool_freecad/ai/message_history.py`
- Create: `tests/unit/test_message_history.py`

- [ ] **Step 1: Write failing test**

```python
# tests/unit/test_message_history.py
import json
from pathlib import Path
import tempfile
from cadtool_freecad.ai.message_history import MessageHistory
from cadtool_freecad.ai.types import Message

def test_append_and_all():
    h = MessageHistory()
    h.append(Message(role="user", content="hi"))
    h.append(Message(role="assistant", content="hello"))
    msgs = h.all()
    assert len(msgs) == 2
    assert msgs[0].role == "user"

def test_clear():
    h = MessageHistory()
    h.append(Message(role="user", content="hi"))
    h.clear()
    assert h.all() == []

def test_save_and_load():
    h = MessageHistory()
    h.append(Message(role="user", content="first"))
    h.append(Message(role="assistant", content="second"))
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
        path = Path(f.name)
    h.save(path)
    h2 = MessageHistory()
    h2.load(path)
    msgs = h2.all()
    assert len(msgs) == 2
    assert msgs[1].content == "second"
    path.unlink()

def test_load_missing_file_is_noop():
    h = MessageHistory()
    h.load(Path("/nonexistent/path.json"))
    assert h.all() == []

def test_all_returns_copy():
    h = MessageHistory()
    h.append(Message(role="user", content="x"))
    copy = h.all()
    copy.clear()
    assert len(h.all()) == 1
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/unit/test_message_history.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implement message_history.py**

```python
# cadtool_freecad/ai/message_history.py
import json
from pathlib import Path
from cadtool_freecad.ai.types import Message

class MessageHistory:
    def __init__(self):
        self._messages: list[Message] = []

    def append(self, message: Message) -> None:
        self._messages.append(message)

    def all(self) -> list[Message]:
        return list(self._messages)

    def clear(self) -> None:
        self._messages.clear()

    def save(self, path: Path) -> None:
        data = [{"role": m.role, "content": m.content} for m in self._messages]
        path.write_text(json.dumps(data, indent=2))

    def load(self, path: Path) -> None:
        if not path.exists():
            return
        data = json.loads(path.read_text())
        self._messages = [Message(role=d["role"], content=d["content"]) for d in data]
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/unit/test_message_history.py -v
```

Expected: all 5 PASS.

- [ ] **Step 5: Commit**

```bash
git add cadtool_freecad/ai/message_history.py tests/unit/test_message_history.py
git commit -m "feat: MessageHistory — in-memory store with JSON persistence"
```

---

### Task 5: FreeCAD mock

**Files:**
- Create: `tests/mocks/freecad_mock.py`

- [ ] **Step 1: Create the mock module**

```python
# tests/mocks/freecad_mock.py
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

def make_object(name: str = "Box", type_id: str = "Part::Box", label: str = "Box", **props) -> MagicMock:
    obj = MagicMock()
    obj.Name = name
    obj.TypeId = type_id
    obj.Label = label
    obj.PropertiesList = list(props.keys())
    for k, v in props.items():
        setattr(obj, k, v)
    return obj
```

- [ ] **Step 2: Verify the mock is importable**

```bash
python -c "from tests.mocks.freecad_mock import install, make_document, make_object; fc = install(); print('ok')"
```

Expected: `ok`

- [ ] **Step 3: Commit**

```bash
git add tests/mocks/freecad_mock.py
git commit -m "test: FreeCAD mock for unit tests — no FreeCAD install required"
```

---

### Task 6: DocumentBridge

**Files:**
- Create: `cadtool_freecad/freecad/document_bridge.py`
- Create: `tests/unit/test_document_bridge.py`

- [ ] **Step 1: Write failing test**

```python
# tests/unit/test_document_bridge.py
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
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/unit/test_document_bridge.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implement document_bridge.py**

```python
# cadtool_freecad/freecad/document_bridge.py
class DocumentBridge:
    def __init__(self, freecad_module=None):
        if freecad_module is None:
            import FreeCAD
            freecad_module = FreeCAD
        self._fc = freecad_module

    @property
    def active_document(self):
        return self._fc.ActiveDocument

    def is_open(self) -> bool:
        return self._fc.ActiveDocument is not None

    def get_objects(self) -> list:
        if not self.is_open():
            return []
        return list(self._fc.ActiveDocument.Objects)

    def get_object(self, name: str):
        if not self.is_open():
            return None
        return self._fc.ActiveDocument.getObject(name)

    def undo(self) -> None:
        if self.is_open():
            self._fc.ActiveDocument.undo()

    def redo(self) -> None:
        if self.is_open():
            self._fc.ActiveDocument.redo()

    def recompute(self) -> None:
        if self.is_open():
            self._fc.ActiveDocument.recompute()
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/unit/test_document_bridge.py -v
```

Expected: all 6 PASS.

- [ ] **Step 5: Commit**

```bash
git add cadtool_freecad/freecad/document_bridge.py tests/unit/test_document_bridge.py
git commit -m "feat: DocumentBridge — safe accessor for FreeCAD.ActiveDocument"
```

---

### Task 7: SnapshotExporter

**Files:**
- Create: `cadtool_freecad/freecad/snapshot_exporter.py`
- Modify: `tests/unit/test_document_bridge.py` — add snapshot tests in new file

- [ ] **Step 1: Write failing test**

```python
# tests/unit/test_snapshot_exporter.py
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
    parsed = json.loads(output.rstrip("... [snapshot truncated]").strip())
    assert "objects" in parsed

def test_to_json_truncates_large_snapshot():
    obj = make_object("BigObj")
    bridge = _make_bridge_with_doc(obj)
    exporter = SnapshotExporter(bridge)
    output = exporter.to_json(max_chars=10)
    assert "[snapshot truncated]" in output
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/unit/test_snapshot_exporter.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implement snapshot_exporter.py**

```python
# cadtool_freecad/freecad/snapshot_exporter.py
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/unit/test_snapshot_exporter.py -v
```

Expected: all 4 PASS.

- [ ] **Step 5: Commit**

```bash
git add cadtool_freecad/freecad/snapshot_exporter.py tests/unit/test_snapshot_exporter.py
git commit -m "feat: SnapshotExporter — serialize FreeCAD document tree to JSON"
```

---

### Task 8: EventListener

**Files:**
- Create: `cadtool_freecad/freecad/event_listener.py`
- Create: `tests/unit/test_event_listener.py`

- [ ] **Step 1: Write failing test**

```python
# tests/unit/test_event_listener.py
from cadtool_freecad.freecad.event_listener import EventListener

def test_starts_stale():
    listener = EventListener()
    assert listener.is_stale() is True

def test_mark_fresh():
    listener = EventListener()
    listener.mark_fresh()
    assert listener.is_stale() is False

def test_mark_stale():
    listener = EventListener()
    listener.mark_fresh()
    listener.mark_stale()
    assert listener.is_stale() is True

def test_on_change_callback_called():
    listener = EventListener()
    calls = []
    listener.on_change(lambda: calls.append(1))
    listener.mark_stale()
    assert len(calls) == 1

def test_multiple_callbacks():
    listener = EventListener()
    results = []
    listener.on_change(lambda: results.append("a"))
    listener.on_change(lambda: results.append("b"))
    listener.mark_stale()
    assert results == ["a", "b"]
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/unit/test_event_listener.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implement event_listener.py**

```python
# cadtool_freecad/freecad/event_listener.py
from typing import Callable

class EventListener:
    def __init__(self):
        self._stale = True
        self._callbacks: list[Callable] = []

    def on_change(self, callback: Callable) -> None:
        self._callbacks.append(callback)

    def mark_stale(self) -> None:
        self._stale = True
        for cb in self._callbacks:
            cb()

    def mark_fresh(self) -> None:
        self._stale = False

    def is_stale(self) -> bool:
        return self._stale

    def attach_to_freecad(self, freecad_module=None) -> None:
        """Attach to FreeCAD document change signals. No-op if FreeCAD unavailable."""
        try:
            if freecad_module is None:
                import FreeCAD
                freecad_module = FreeCAD
            try:
                import FreeCADGui
                FreeCADGui.addDocumentObserver(_DocumentObserver(self.mark_stale))
            except Exception:
                pass
        except ImportError:
            pass

class _DocumentObserver:
    def __init__(self, on_change: Callable):
        self._on_change = on_change

    def slotChangedObject(self, obj, prop):
        self._on_change()

    def slotNewDocument(self, doc):
        self._on_change()

    def slotDeletedDocument(self, doc):
        self._on_change()
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/unit/test_event_listener.py -v
```

Expected: all 5 PASS.

- [ ] **Step 5: Commit**

```bash
git add cadtool_freecad/freecad/event_listener.py tests/unit/test_event_listener.py
git commit -m "feat: EventListener — marks snapshot stale on FreeCAD document change"
```

---

### Task 9: BaseProvider and ProviderRouter

**Files:**
- Create: `cadtool_freecad/ai/providers/base.py`
- Create: `cadtool_freecad/ai/provider_router.py`
- Create: `tests/unit/test_providers.py` (partial — full provider tests added in Tasks 10–12)

- [ ] **Step 1: Write failing test**

```python
# tests/unit/test_providers.py
from unittest.mock import MagicMock, patch
from cadtool_freecad.ai.providers.base import BaseProvider
from cadtool_freecad.ai.provider_router import build_provider
from cadtool_freecad.config.config import AppConfig, ProviderConfig

def test_base_provider_is_abstract():
    import inspect
    assert inspect.isabstract(BaseProvider)

def test_build_provider_claude():
    config = AppConfig(provider=ProviderConfig(name="claude", api_key="test"))
    with patch("cadtool_freecad.ai.providers.claude.anthropic"):
        provider = build_provider(config)
    from cadtool_freecad.ai.providers.claude import ClaudeProvider
    assert isinstance(provider, ClaudeProvider)

def test_build_provider_unknown_raises():
    config = AppConfig(provider=ProviderConfig(name="unknown"))
    try:
        build_provider(config)
        assert False, "should have raised"
    except ValueError as e:
        assert "unknown" in str(e).lower()
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/unit/test_providers.py::test_base_provider_is_abstract -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implement base.py**

```python
# cadtool_freecad/ai/providers/base.py
from abc import ABC, abstractmethod
from typing import Iterator
from cadtool_freecad.ai.types import Message, ToolSchema, Response

class BaseProvider(ABC):
    @abstractmethod
    def chat(self, messages: list[Message], tools: list[ToolSchema]) -> Response:
        ...
```

- [ ] **Step 4: Implement provider_router.py**

```python
# cadtool_freecad/ai/provider_router.py
from cadtool_freecad.ai.providers.base import BaseProvider
from cadtool_freecad.config.config import AppConfig

def build_provider(config: AppConfig) -> BaseProvider:
    name = config.provider.name
    if name == "claude":
        from cadtool_freecad.ai.providers.claude import ClaudeProvider
        return ClaudeProvider(config.provider)
    if name == "openai":
        from cadtool_freecad.ai.providers.openai import OpenAIProvider
        return OpenAIProvider(config.provider)
    if name == "ollama":
        from cadtool_freecad.ai.providers.ollama import OllamaProvider
        return OllamaProvider(config.provider)
    raise ValueError(f"Unknown provider: {name!r}. Valid values: claude, openai, ollama")
```

- [ ] **Step 5: Create stub claude.py so the router test can import it**

```python
# cadtool_freecad/ai/providers/claude.py
import anthropic
from cadtool_freecad.ai.providers.base import BaseProvider
from cadtool_freecad.ai.types import Message, ToolSchema, Response, ToolCall
from cadtool_freecad.config.config import ProviderConfig

class ClaudeProvider(BaseProvider):
    def __init__(self, config: ProviderConfig):
        self._client = anthropic.Anthropic(api_key=config.api_key or None)
        self._model = config.model or "claude-sonnet-4-6"

    def chat(self, messages: list[Message], tools: list[ToolSchema]) -> Response:
        raise NotImplementedError("Implemented in Task 10")
```

- [ ] **Step 6: Run tests to verify they pass**

```bash
pytest tests/unit/test_providers.py -v
```

Expected: all 3 PASS.

- [ ] **Step 7: Commit**

```bash
git add cadtool_freecad/ai/providers/base.py cadtool_freecad/ai/provider_router.py cadtool_freecad/ai/providers/claude.py tests/unit/test_providers.py
git commit -m "feat: BaseProvider interface and ProviderRouter factory"
```

---

### Task 10: ClaudeProvider

**Files:**
- Modify: `cadtool_freecad/ai/providers/claude.py`
- Modify: `tests/unit/test_providers.py` — add Claude tests

- [ ] **Step 1: Write failing test (append to test_providers.py)**

```python
# append to tests/unit/test_providers.py

def test_claude_provider_chat_text_response():
    from unittest.mock import MagicMock, patch
    from cadtool_freecad.ai.providers.claude import ClaudeProvider
    from cadtool_freecad.ai.types import Message, ToolSchema
    from cadtool_freecad.config.config import ProviderConfig

    config = ProviderConfig(name="claude", api_key="test-key", model="claude-haiku-4-5-20251001")

    text_block = MagicMock()
    text_block.type = "text"
    text_block.text = "I can help with that."

    mock_response = MagicMock()
    mock_response.content = [text_block]

    with patch("anthropic.Anthropic") as MockClient:
        MockClient.return_value.messages.create.return_value = mock_response
        provider = ClaudeProvider(config)
        response = provider.chat([Message(role="user", content="Hello")], [])

    assert response.content == "I can help with that."
    assert response.tool_calls == []

def test_claude_provider_chat_with_tool_call():
    from unittest.mock import MagicMock, patch
    from cadtool_freecad.ai.providers.claude import ClaudeProvider
    from cadtool_freecad.ai.types import Message, ToolSchema
    from cadtool_freecad.config.config import ProviderConfig

    config = ProviderConfig(name="claude", api_key="test-key", model="claude-haiku-4-5-20251001")

    tool_block = MagicMock()
    tool_block.type = "tool_use"
    tool_block.id = "tc_001"
    tool_block.name = "get_objects"
    tool_block.input = {}

    mock_response = MagicMock()
    mock_response.content = [tool_block]

    with patch("anthropic.Anthropic") as MockClient:
        MockClient.return_value.messages.create.return_value = mock_response
        provider = ClaudeProvider(config)
        response = provider.chat([Message(role="user", content="list objects")], [])

    assert len(response.tool_calls) == 1
    assert response.tool_calls[0].name == "get_objects"
    assert response.tool_calls[0].id == "tc_001"
```

- [ ] **Step 2: Run to verify tests fail**

```bash
pytest tests/unit/test_providers.py::test_claude_provider_chat_text_response -v
```

Expected: FAIL — `NotImplementedError`.

- [ ] **Step 3: Implement ClaudeProvider.chat**

```python
# cadtool_freecad/ai/providers/claude.py
import anthropic
from cadtool_freecad.ai.providers.base import BaseProvider
from cadtool_freecad.ai.types import Message, ToolSchema, Response, ToolCall
from cadtool_freecad.config.config import ProviderConfig

class ClaudeProvider(BaseProvider):
    def __init__(self, config: ProviderConfig):
        self._client = anthropic.Anthropic(api_key=config.api_key or None)
        self._model = config.model or "claude-sonnet-4-6"

    def chat(self, messages: list[Message], tools: list[ToolSchema]) -> Response:
        system = next((m.content for m in messages if m.role == "system"), "")
        api_messages = [
            {"role": m.role, "content": m.content}
            for m in messages
            if m.role != "system"
        ]
        kwargs: dict = {
            "model": self._model,
            "max_tokens": 4096,
            "messages": api_messages,
        }
        if system:
            kwargs["system"] = system
        if tools:
            kwargs["tools"] = [
                {"name": t.name, "description": t.description, "input_schema": t.parameters}
                for t in tools
            ]
        resp = self._client.messages.create(**kwargs)
        content = ""
        tool_calls: list[ToolCall] = []
        for block in resp.content:
            if block.type == "text":
                content += block.text
            elif block.type == "tool_use":
                tool_calls.append(ToolCall(id=block.id, name=block.name, arguments=block.input))
        return Response(content=content, tool_calls=tool_calls)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/unit/test_providers.py -v
```

Expected: all 5 PASS.

- [ ] **Step 5: Commit**

```bash
git add cadtool_freecad/ai/providers/claude.py tests/unit/test_providers.py
git commit -m "feat: ClaudeProvider — Anthropic SDK implementation"
```

---

### Task 11: OpenAIProvider

**Files:**
- Create: `cadtool_freecad/ai/providers/openai.py`
- Modify: `tests/unit/test_providers.py` — add OpenAI tests

- [ ] **Step 1: Write failing test (append to test_providers.py)**

```python
# append to tests/unit/test_providers.py

def test_openai_provider_chat_text_response():
    from unittest.mock import MagicMock, patch
    from cadtool_freecad.ai.providers.openai import OpenAIProvider
    from cadtool_freecad.ai.types import Message
    from cadtool_freecad.config.config import ProviderConfig

    config = ProviderConfig(name="openai", api_key="test-key", model="gpt-4o")

    mock_message = MagicMock()
    mock_message.content = "Here is the result."
    mock_message.tool_calls = None

    mock_choice = MagicMock()
    mock_choice.message = mock_message

    mock_response = MagicMock()
    mock_response.choices = [mock_choice]

    with patch("openai.OpenAI") as MockClient:
        MockClient.return_value.chat.completions.create.return_value = mock_response
        provider = OpenAIProvider(config)
        response = provider.chat([Message(role="user", content="Hello")], [])

    assert response.content == "Here is the result."
    assert response.tool_calls == []
```

- [ ] **Step 2: Run to verify test fails**

```bash
pytest tests/unit/test_providers.py::test_openai_provider_chat_text_response -v
```

Expected: `ImportError` — `openai.py` doesn't exist.

- [ ] **Step 3: Implement openai.py**

```python
# cadtool_freecad/ai/providers/openai.py
import json
import openai
from cadtool_freecad.ai.providers.base import BaseProvider
from cadtool_freecad.ai.types import Message, ToolSchema, Response, ToolCall
from cadtool_freecad.config.config import ProviderConfig

class OpenAIProvider(BaseProvider):
    def __init__(self, config: ProviderConfig):
        self._client = openai.OpenAI(
            api_key=config.api_key or None,
            base_url=config.base_url or None,
        )
        self._model = config.model or "gpt-4o"

    def _to_api_messages(self, messages: list[Message]) -> list[dict]:
        result = []
        for m in messages:
            if m.tool_call_id:
                result.append({"role": "tool", "tool_call_id": m.tool_call_id, "content": m.content})
            elif m.tool_calls:
                result.append({
                    "role": "assistant",
                    "content": m.content,
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {"name": tc.name, "arguments": json.dumps(tc.arguments)},
                        }
                        for tc in m.tool_calls
                    ],
                })
            else:
                result.append({"role": m.role, "content": m.content})
        return result

    def chat(self, messages: list[Message], tools: list[ToolSchema]) -> Response:
        kwargs: dict = {"model": self._model, "messages": self._to_api_messages(messages)}
        if tools:
            kwargs["tools"] = [
                {"type": "function", "function": {"name": t.name, "description": t.description, "parameters": t.parameters}}
                for t in tools
            ]
        resp = self._client.chat.completions.create(**kwargs)
        msg = resp.choices[0].message
        tool_calls: list[ToolCall] = []
        if msg.tool_calls:
            for tc in msg.tool_calls:
                tool_calls.append(ToolCall(
                    id=tc.id,
                    name=tc.function.name,
                    arguments=json.loads(tc.function.arguments),
                ))
        return Response(content=msg.content or "", tool_calls=tool_calls)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/unit/test_providers.py -v
```

Expected: all 6 PASS.

- [ ] **Step 5: Commit**

```bash
git add cadtool_freecad/ai/providers/openai.py tests/unit/test_providers.py
git commit -m "feat: OpenAIProvider — OpenAI SDK implementation"
```

---

### Task 12: OllamaProvider

**Files:**
- Create: `cadtool_freecad/ai/providers/ollama.py`
- Modify: `tests/unit/test_providers.py` — add Ollama tests

- [ ] **Step 1: Write failing test (append to test_providers.py)**

```python
# append to tests/unit/test_providers.py

def test_ollama_provider_chat_text_response():
    from unittest.mock import MagicMock, patch
    from cadtool_freecad.ai.providers.ollama import OllamaProvider
    from cadtool_freecad.ai.types import Message
    from cadtool_freecad.config.config import ProviderConfig
    import json

    config = ProviderConfig(name="ollama", model="llama3.2", base_url="http://localhost:11434")

    mock_resp = MagicMock()
    mock_resp.json.return_value = {"message": {"content": "Done.", "tool_calls": None}, "done": True}
    mock_resp.raise_for_status = MagicMock()

    with patch("requests.post", return_value=mock_resp):
        provider = OllamaProvider(config)
        response = provider.chat([Message(role="user", content="Hello")], [])

    assert response.content == "Done."
    assert response.tool_calls == []
```

- [ ] **Step 2: Run to verify test fails**

```bash
pytest tests/unit/test_providers.py::test_ollama_provider_chat_text_response -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implement ollama.py**

```python
# cadtool_freecad/ai/providers/ollama.py
import json
import requests
from cadtool_freecad.ai.providers.base import BaseProvider
from cadtool_freecad.ai.types import Message, ToolSchema, Response, ToolCall
from cadtool_freecad.config.config import ProviderConfig

class OllamaProvider(BaseProvider):
    def __init__(self, config: ProviderConfig):
        self._base_url = (config.base_url or "http://localhost:11434").rstrip("/")
        self._model = config.model or "llama3.2"

    def _to_api_messages(self, messages: list[Message]) -> list[dict]:
        return [{"role": m.role, "content": m.content} for m in messages]

    def chat(self, messages: list[Message], tools: list[ToolSchema]) -> Response:
        payload: dict = {
            "model": self._model,
            "messages": self._to_api_messages(messages),
            "stream": False,
        }
        if tools:
            payload["tools"] = [
                {"type": "function", "function": {"name": t.name, "description": t.description, "parameters": t.parameters}}
                for t in tools
            ]
        resp = requests.post(f"{self._base_url}/api/chat", json=payload, timeout=120)
        resp.raise_for_status()
        data = resp.json()
        msg = data.get("message", {})
        tool_calls: list[ToolCall] = []
        for tc in msg.get("tool_calls") or []:
            fn = tc.get("function", {})
            tool_calls.append(ToolCall(
                id=tc.get("id", fn.get("name", "")),
                name=fn.get("name", ""),
                arguments=fn.get("arguments", {}),
            ))
        return Response(content=msg.get("content", ""), tool_calls=tool_calls)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/unit/test_providers.py -v
```

Expected: all 7 PASS.

- [ ] **Step 5: Commit**

```bash
git add cadtool_freecad/ai/providers/ollama.py tests/unit/test_providers.py
git commit -m "feat: OllamaProvider — Ollama HTTP API implementation"
```

---

### Task 13: ToolRegistry

**Files:**
- Create: `cadtool_freecad/ai/tool_registry.py`
- Create: `tests/unit/test_tool_registry.py`

- [ ] **Step 1: Write failing test**

```python
# tests/unit/test_tool_registry.py
from cadtool_freecad.ai.tool_registry import ToolRegistry
from cadtool_freecad.ai.types import ToolSchema, ToolResult

def _make_schema(name: str) -> ToolSchema:
    return ToolSchema(name=name, description=f"Tool {name}", parameters={"type": "object", "properties": {}, "required": []})

def test_register_and_schemas():
    reg = ToolRegistry()
    reg.register(_make_schema("my_tool"), lambda _: ToolResult(tool_call_id="", content="ok"))
    schemas = reg.schemas()
    assert len(schemas) == 1
    assert schemas[0].name == "my_tool"

def test_execute_calls_handler():
    reg = ToolRegistry()
    reg.register(_make_schema("greet"), lambda args: ToolResult(tool_call_id="", content=f"hello {args.get('name', '')}"))
    result = reg.execute("greet", {"name": "world"})
    assert result.content == "hello world"
    assert result.is_error is False

def test_execute_unknown_tool_returns_error():
    reg = ToolRegistry()
    result = reg.execute("nope", {})
    assert result.is_error is True
    assert "nope" in result.content.lower() or "unknown" in result.content.lower()

def test_execute_handler_exception_returns_error():
    reg = ToolRegistry()
    def bad(_args):
        raise RuntimeError("boom")
    reg.register(_make_schema("bad_tool"), bad)
    result = reg.execute("bad_tool", {})
    assert result.is_error is True
    assert "boom" in result.content

def test_has():
    reg = ToolRegistry()
    reg.register(_make_schema("t"), lambda _: ToolResult(tool_call_id="", content=""))
    assert reg.has("t") is True
    assert reg.has("missing") is False
```

- [ ] **Step 2: Run to verify tests fail**

```bash
pytest tests/unit/test_tool_registry.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implement tool_registry.py**

```python
# cadtool_freecad/ai/tool_registry.py
from dataclasses import dataclass
from typing import Any, Callable
from cadtool_freecad.ai.types import ToolSchema, ToolResult

@dataclass
class _ToolDefinition:
    schema: ToolSchema
    handler: Callable[[dict[str, Any]], ToolResult]

class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, _ToolDefinition] = {}

    def register(self, schema: ToolSchema, handler: Callable[[dict[str, Any]], ToolResult]) -> None:
        self._tools[schema.name] = _ToolDefinition(schema=schema, handler=handler)

    def schemas(self) -> list[ToolSchema]:
        return [t.schema for t in self._tools.values()]

    def execute(self, name: str, arguments: dict[str, Any]) -> ToolResult:
        if name not in self._tools:
            return ToolResult(tool_call_id="", content=f"Unknown tool: {name!r}", is_error=True)
        try:
            return self._tools[name].handler(arguments)
        except Exception as exc:
            return ToolResult(tool_call_id="", content=str(exc), is_error=True)

    def has(self, name: str) -> bool:
        return name in self._tools
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/unit/test_tool_registry.py -v
```

Expected: all 5 PASS.

- [ ] **Step 5: Commit**

```bash
git add cadtool_freecad/ai/tool_registry.py tests/unit/test_tool_registry.py
git commit -m "feat: ToolRegistry — register and execute named AI tool calls"
```

---

### Task 14: ToolExecutor (base tools)

**Files:**
- Create: `cadtool_freecad/freecad/tool_executor.py`
- Create: `tests/unit/test_tool_executor.py`

- [ ] **Step 1: Write failing test**

```python
# tests/unit/test_tool_executor.py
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
```

- [ ] **Step 2: Run to verify tests fail**

```bash
pytest tests/unit/test_tool_executor.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implement tool_executor.py**

```python
# cadtool_freecad/freecad/tool_executor.py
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

    _obj_schema = {"type": "object", "properties": {}, "required": []}
    _name_schema = {"type": "object", "properties": {"name": {"type": "string", "description": "Object name"}}, "required": ["name"]}

    registry.register(ToolSchema("get_objects", "List all objects in the active FreeCAD document", _obj_schema), get_objects)
    registry.register(ToolSchema("get_object_properties", "Get all properties of a named FreeCAD object", _name_schema), get_object_properties)
    registry.register(ToolSchema("undo", "Undo the last FreeCAD operation", _obj_schema), undo)
    registry.register(ToolSchema("redo", "Redo the last undone FreeCAD operation", _obj_schema), redo)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/unit/test_tool_executor.py -v
```

Expected: all 5 PASS.

- [ ] **Step 5: Commit**

```bash
git add cadtool_freecad/freecad/tool_executor.py tests/unit/test_tool_executor.py
git commit -m "feat: base FreeCAD tools — get_objects, get_object_properties, undo, redo"
```

---

### Task 15: MacroRunner

**Files:**
- Create: `cadtool_freecad/freecad/macro_runner.py`
- Create: `tests/unit/test_macro_runner.py`

- [ ] **Step 1: Write failing test**

```python
# tests/unit/test_macro_runner.py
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
```

- [ ] **Step 2: Run to verify tests fail**

```bash
pytest tests/unit/test_macro_runner.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implement macro_runner.py**

```python
# cadtool_freecad/freecad/macro_runner.py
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/unit/test_macro_runner.py -v
```

Expected: all 4 PASS.

- [ ] **Step 5: Commit**

```bash
git add cadtool_freecad/freecad/macro_runner.py tests/unit/test_macro_runner.py
git commit -m "feat: MacroRunner — execute AI-generated Python macros with rollback on error"
```

---

### Task 16: ContextBuilder

**Files:**
- Create: `cadtool_freecad/ai/context_builder.py`
- Create: `tests/unit/test_context_builder.py`

- [ ] **Step 1: Write failing test**

```python
# tests/unit/test_context_builder.py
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
```

- [ ] **Step 2: Run to verify tests fail**

```bash
pytest tests/unit/test_context_builder.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implement context_builder.py**

```python
# cadtool_freecad/ai/context_builder.py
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/unit/test_context_builder.py -v
```

Expected: all 4 PASS.

- [ ] **Step 5: Commit**

```bash
git add cadtool_freecad/ai/context_builder.py tests/unit/test_context_builder.py
git commit -m "feat: ContextBuilder — assemble system prompt and FreeCAD snapshot before each AI call"
```

---

### Task 17: ConversationManager

**Files:**
- Create: `cadtool_freecad/ai/conversation_manager.py`
- Create: `tests/unit/test_conversation_manager.py`

- [ ] **Step 1: Write failing test**

```python
# tests/unit/test_conversation_manager.py
from unittest.mock import MagicMock, patch
from cadtool_freecad.ai.conversation_manager import ConversationManager
from cadtool_freecad.ai.types import Response, ToolCall, ToolResult, Delta
from cadtool_freecad.config.config import AppConfig, ProviderConfig

def _make_manager(provider_response: Response):
    mock_provider = MagicMock()
    mock_provider.chat.return_value = provider_response

    context_builder = MagicMock()
    context_builder.build.return_value = []

    registry = MagicMock()
    registry.schemas.return_value = []

    config = AppConfig(provider=ProviderConfig(name="claude"))
    with patch("cadtool_freecad.ai.conversation_manager.build_provider", return_value=mock_provider):
        manager = ConversationManager(config, context_builder, registry)
    return manager, mock_provider, registry

def test_send_simple_response_yields_deltas():
    manager, _, _ = _make_manager(Response(content="Hello world"))
    deltas = list(manager.send("hi"))
    text = "".join(d.content for d in deltas if d.content)
    assert text == "Hello world"

def test_send_appends_to_history():
    manager, _, _ = _make_manager(Response(content="reply"))
    list(manager.send("question"))
    history = manager.history.all()
    assert history[0].role == "user"
    assert history[0].content == "question"
    assert history[1].role == "assistant"
    assert history[1].content == "reply"

def test_send_executes_tool_calls():
    tool_call = ToolCall(id="tc1", name="get_objects", arguments={})
    first_response = Response(content="", tool_calls=[tool_call])
    second_response = Response(content="Here are the objects.")

    mock_provider = MagicMock()
    mock_provider.chat.side_effect = [first_response, second_response]

    registry = MagicMock()
    registry.schemas.return_value = []
    registry.execute.return_value = ToolResult(tool_call_id="tc1", content="Box1 (Part::Box): Box")

    context_builder = MagicMock()
    context_builder.build.return_value = []

    config = AppConfig(provider=ProviderConfig(name="claude"))
    with patch("cadtool_freecad.ai.conversation_manager.build_provider", return_value=mock_provider):
        manager = ConversationManager(config, context_builder, registry)

    deltas = list(manager.send("list objects"))
    registry.execute.assert_called_once_with("get_objects", {})
    text = "".join(d.content for d in deltas if d.content)
    assert "Here are the objects." in text

def test_final_delta_is_final():
    manager, _, _ = _make_manager(Response(content="done"))
    deltas = list(manager.send("x"))
    assert deltas[-1].is_final is True
```

- [ ] **Step 2: Run to verify tests fail**

```bash
pytest tests/unit/test_conversation_manager.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implement conversation_manager.py**

```python
# cadtool_freecad/ai/conversation_manager.py
from typing import Iterator
from cadtool_freecad.ai.types import Message, Delta, ToolCall, ToolResult
from cadtool_freecad.ai.message_history import MessageHistory
from cadtool_freecad.ai.context_builder import ContextBuilder
from cadtool_freecad.ai.tool_registry import ToolRegistry
from cadtool_freecad.ai.provider_router import build_provider
from cadtool_freecad.config.config import AppConfig

class ConversationManager:
    def __init__(self, config: AppConfig, context_builder: ContextBuilder, registry: ToolRegistry):
        self._provider = build_provider(config)
        self._context_builder = context_builder
        self._registry = registry
        self._history = MessageHistory()

    @property
    def history(self) -> MessageHistory:
        return self._history

    def send(self, user_text: str) -> Iterator[Delta]:
        self._history.append(Message(role="user", content=user_text))
        messages = self._context_builder.build(self._history.all())
        response = self._provider.chat(messages, self._registry.schemas())

        if response.tool_calls:
            self._history.append(Message(role="assistant", content=response.content, tool_calls=response.tool_calls))
            yield from self._handle_tool_calls(response.tool_calls)
        else:
            self._history.append(Message(role="assistant", content=response.content))
            for char in response.content:
                yield Delta(content=char)
            yield Delta(is_final=True)

    def _handle_tool_calls(self, tool_calls: list[ToolCall]) -> Iterator[Delta]:
        for tc in tool_calls:
            result = self._registry.execute(tc.name, tc.arguments)
            result.tool_call_id = tc.id
            self._history.append(Message(role="tool", content=result.content, tool_call_id=tc.id))

        messages = self._context_builder.build(self._history.all())
        response = self._provider.chat(messages, self._registry.schemas())
        self._history.append(Message(role="assistant", content=response.content))

        for char in response.content:
            yield Delta(content=char)
        yield Delta(is_final=True)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/unit/test_conversation_manager.py -v
```

Expected: all 4 PASS.

- [ ] **Step 5: Run the full unit test suite**

```bash
pytest tests/unit/ -v
```

Expected: all tests PASS.

- [ ] **Step 6: Commit**

```bash
git add cadtool_freecad/ai/conversation_manager.py tests/unit/test_conversation_manager.py
git commit -m "feat: ConversationManager — coordinate full AI turn with tool call execution"
```

---

### Task 18: StatusBar

**Files:**
- Create: `cadtool_freecad/app/status_bar.py`

- [ ] **Step 1: Implement status_bar.py**

(The StatusBar is a Qt widget. We verify it visually in Task 21 when the full app runs. No unit test — Qt widget construction requires a QApplication.)

```python
# cadtool_freecad/app/status_bar.py
from PySide6.QtWidgets import QStatusBar, QLabel
from PySide6.QtCore import QTimer

class AIStatusBar(QStatusBar):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._label = QLabel("")
        self.addPermanentWidget(self._label)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._clear)

    def set_thinking(self) -> None:
        self._label.setText("AI: thinking...")
        self._label.setStyleSheet("color: #89b4fa;")
        self._timer.stop()

    def set_message(self, text: str, duration_ms: int = 5000) -> None:
        self._label.setText(text)
        self._label.setStyleSheet("color: #a6e3a1;")
        self._timer.start(duration_ms)

    def set_error(self, msg: str, duration_ms: int = 8000) -> None:
        self._label.setText(f"Error: {msg}")
        self._label.setStyleSheet("color: #f38ba8;")
        self._timer.start(duration_ms)

    def _clear(self) -> None:
        self._label.setText("")
```

- [ ] **Step 2: Commit**

```bash
git add cadtool_freecad/app/status_bar.py
git commit -m "feat: AIStatusBar — AI activity indicator (thinking / message / error)"
```

---

### Task 19: ChatPanel

**Files:**
- Create: `cadtool_freecad/app/chat_panel.py`

- [ ] **Step 1: Implement chat_panel.py**

```python
# cadtool_freecad/app/chat_panel.py
from PySide6.QtWidgets import QWidget, QVBoxLayout, QTextEdit, QPushButton, QHBoxLayout
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QKeyEvent
from cadtool_freecad.ai.conversation_manager import ConversationManager

class _StreamWorker(QThread):
    delta_received = Signal(str)
    finished = Signal()
    error = Signal(str)

    def __init__(self, manager: ConversationManager, text: str):
        super().__init__()
        self._manager = manager
        self._text = text

    def run(self):
        try:
            for delta in self._manager.send(self._text):
                if delta.content:
                    self.delta_received.emit(delta.content)
        except Exception as exc:
            self.error.emit(str(exc))
        finally:
            self.finished.emit()

class ChatPanel(QWidget):
    def __init__(self, manager: ConversationManager, parent=None):
        super().__init__(parent)
        self._manager = manager
        self._worker: _StreamWorker | None = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        self._history_view = QTextEdit()
        self._history_view.setReadOnly(True)
        self._history_view.setStyleSheet(
            "background: #1e1e2e; color: #cdd6f4; font-family: monospace; font-size: 13px;"
        )
        layout.addWidget(self._history_view, stretch=1)

        input_row = QHBoxLayout()
        self._input = QTextEdit()
        self._input.setMaximumHeight(80)
        self._input.setPlaceholderText("Ask the AI... (Enter to send, Shift+Enter for newline)")
        self._input.setStyleSheet("background: #313244; color: #cdd6f4; font-size: 13px;")
        self._input.installEventFilter(self)
        input_row.addWidget(self._input, stretch=1)

        send_btn = QPushButton("Send")
        send_btn.clicked.connect(self._send)
        input_row.addWidget(send_btn)
        layout.addLayout(input_row)

    def eventFilter(self, obj, event):
        from PySide6.QtCore import QEvent
        if obj is self._input and event.type() == QEvent.Type.KeyPress:
            key_event = QKeyEvent(event)
            if key_event.key() == Qt.Key.Key_Return and not (key_event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
                self._send()
                return True
        return super().eventFilter(obj, event)

    def _send(self):
        text = self._input.toPlainText().strip()
        if not text or self._worker is not None:
            return
        self._input.clear()
        self._history_view.append(f"<b>You:</b> {text}<br/><b>AI:</b> ")
        self._worker = _StreamWorker(self._manager, text)
        self._worker.delta_received.connect(self._on_delta)
        self._worker.finished.connect(self._on_done)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_delta(self, text: str):
        cursor = self._history_view.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        cursor.insertText(text)
        self._history_view.setTextCursor(cursor)
        self._history_view.ensureCursorVisible()

    def _on_done(self):
        self._history_view.append("")
        self._worker = None

    def _on_error(self, msg: str):
        self._history_view.append(f"<span style='color:#f38ba8'>Error: {msg}</span>")
        self._worker = None
```

- [ ] **Step 2: Commit**

```bash
git add cadtool_freecad/app/chat_panel.py
git commit -m "feat: ChatPanel — docked chat widget with streaming AI responses"
```

---

### Task 20: CommandPalette

**Files:**
- Create: `cadtool_freecad/app/command_palette.py`

- [ ] **Step 1: Implement command_palette.py**

```python
# cadtool_freecad/app/command_palette.py
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLineEdit, QLabel
from PySide6.QtCore import Qt, QThread, Signal
from cadtool_freecad.ai.conversation_manager import ConversationManager
from cadtool_freecad.app.status_bar import AIStatusBar

class _QuickWorker(QThread):
    result = Signal(str)
    error = Signal(str)

    def __init__(self, manager: ConversationManager, text: str):
        super().__init__()
        self._manager = manager
        self._text = text

    def run(self):
        try:
            content = "".join(d.content for d in self._manager.send(self._text) if d.content)
            self.result.emit(content)
        except Exception as exc:
            self.error.emit(str(exc))

class CommandPalette(QWidget):
    def __init__(self, manager: ConversationManager, status_bar: AIStatusBar, parent=None):
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self._manager = manager
        self._status_bar = status_bar
        self._worker: _QuickWorker | None = None
        self._setup_ui()

    def _setup_ui(self):
        self.setFixedWidth(600)
        self.setStyleSheet(
            "QWidget { background: #1e1e2e; border: 1px solid #4a90d9; border-radius: 8px; }"
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 8)

        self._input = QLineEdit()
        self._input.setPlaceholderText("Ask AI or give a command... (Enter to run, Esc to close)")
        self._input.setStyleSheet(
            "background: #313244; color: #cdd6f4; font-size: 15px; padding: 8px; border: none;"
        )
        self._input.returnPressed.connect(self._run)
        layout.addWidget(self._input)

        hint = QLabel("Ctrl+K to open · Esc to dismiss")
        hint.setStyleSheet("color: #6c7086; font-size: 11px; border: none;")
        layout.addWidget(hint)

    def show_centered(self):
        if self.parent():
            geo = self.parent().geometry()
            self.move(geo.x() + (geo.width() - self.width()) // 2, geo.y() + geo.height() // 4)
        self._input.clear()
        self.show()
        self._input.setFocus()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.hide()
        super().keyPressEvent(event)

    def _run(self):
        text = self._input.text().strip()
        if not text or self._worker is not None:
            return
        self.hide()
        self._status_bar.set_thinking()
        self._worker = _QuickWorker(self._manager, text)
        self._worker.result.connect(self._on_result)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_result(self, content: str):
        preview = content[:120] + ("..." if len(content) > 120 else "")
        self._status_bar.set_message(preview)
        self._worker = None

    def _on_error(self, msg: str):
        self._status_bar.set_error(msg)
        self._worker = None
```

- [ ] **Step 2: Commit**

```bash
git add cadtool_freecad/app/command_palette.py
git commit -m "feat: CommandPalette — Ctrl+K floating AI command overlay"
```

---

### Task 21: MainWindow

**Files:**
- Create: `cadtool_freecad/app/main_window.py`

- [ ] **Step 1: Implement main_window.py**

```python
# cadtool_freecad/app/main_window.py
from PySide6.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QDockWidget, QLabel
from PySide6.QtCore import Qt
from PySide6.QtGui import QShortcut, QKeySequence
from cadtool_freecad.app.chat_panel import ChatPanel
from cadtool_freecad.app.command_palette import CommandPalette
from cadtool_freecad.app.status_bar import AIStatusBar
from cadtool_freecad.ai.conversation_manager import ConversationManager

class MainWindow(QMainWindow):
    def __init__(self, manager: ConversationManager):
        super().__init__()
        self._manager = manager
        self.setWindowTitle("CADTool FreeCAD")
        self.resize(1400, 900)
        self._setup_ui()
        self._setup_shortcuts()

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)

        viewport = self._create_viewport()
        layout.addWidget(viewport, stretch=3)

        self._chat_panel = ChatPanel(self._manager)
        dock = QDockWidget("AI Assistant", self)
        dock.setWidget(self._chat_panel)
        dock.setAllowedAreas(Qt.DockWidgetArea.RightDockWidgetArea | Qt.DockWidgetArea.BottomDockWidgetArea)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)

        self._status_bar = AIStatusBar()
        self.setStatusBar(self._status_bar)

        self._command_palette = CommandPalette(self._manager, self._status_bar, parent=self)
        self._command_palette.hide()

    def _create_viewport(self) -> QWidget:
        try:
            import FreeCADGui
            FreeCADGui.showMainWindow()
            mw = FreeCADGui.getMainWindow()
            if mw:
                return QWidget.createWindowContainer(mw.windowHandle(), self)
        except Exception:
            pass
        placeholder = QWidget()
        placeholder.setStyleSheet("background: #1a1a2e;")
        label = QLabel("FreeCAD Viewport", placeholder)
        label.setStyleSheet("color: #6c7086; font-size: 16px;")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        return placeholder

    def _setup_shortcuts(self):
        shortcut = QShortcut(QKeySequence("Ctrl+K"), self)
        shortcut.activated.connect(self._show_command_palette)

    def _show_command_palette(self):
        self._command_palette.show_centered()
```

- [ ] **Step 2: Commit**

```bash
git add cadtool_freecad/app/main_window.py
git commit -m "feat: MainWindow — Qt window with FreeCAD viewport, chat dock, and Ctrl+K palette"
```

---

### Task 22: Entry point and FreeCAD startup check

**Files:**
- Create: `cadtool_freecad/app/main.py`

- [ ] **Step 1: Implement main.py**

```python
# cadtool_freecad/app/main.py
import sys

def _check_freecad() -> bool:
    try:
        import FreeCAD
        return True
    except ImportError:
        return False

def _show_freecad_error() -> None:
    from PySide6.QtWidgets import QApplication, QMessageBox
    app = QApplication.instance() or QApplication(sys.argv)
    box = QMessageBox()
    box.setWindowTitle("FreeCAD Not Found")
    box.setText("CADTool requires FreeCAD to be installed and importable.")
    box.setInformativeText(
        "Install FreeCAD from https://www.freecad.org/downloads.php\n\n"
        "Windows: add <FreeCAD install dir>\\bin to your PATH, then run:\n"
        "  set PYTHONPATH=<FreeCAD install dir>\\lib\n\n"
        "Linux/macOS: install via package manager or AppImage."
    )
    box.setIcon(QMessageBox.Icon.Critical)
    box.exec()

def main() -> None:
    if not _check_freecad():
        _show_freecad_error()
        sys.exit(1)

    from PySide6.QtWidgets import QApplication
    from cadtool_freecad.config.config import load_config
    from cadtool_freecad.freecad.document_bridge import DocumentBridge
    from cadtool_freecad.freecad.snapshot_exporter import SnapshotExporter
    from cadtool_freecad.freecad.event_listener import EventListener
    from cadtool_freecad.freecad.tool_executor import register_base_tools
    from cadtool_freecad.freecad.macro_runner import MacroRunner
    from cadtool_freecad.ai.tool_registry import ToolRegistry
    from cadtool_freecad.ai.types import ToolSchema
    from cadtool_freecad.ai.context_builder import ContextBuilder
    from cadtool_freecad.ai.conversation_manager import ConversationManager
    from cadtool_freecad.app.main_window import MainWindow

    app = QApplication.instance() or QApplication(sys.argv)

    config = load_config()
    bridge = DocumentBridge()
    exporter = SnapshotExporter(bridge)
    listener = EventListener()
    listener.attach_to_freecad()

    registry = ToolRegistry()
    macro_runner = MacroRunner(bridge)
    register_base_tools(registry, bridge, exporter)
    registry.register(
        ToolSchema(
            name="run_macro",
            description="Execute a FreeCAD Python macro for operations not covered by other tools",
            parameters={
                "type": "object",
                "properties": {"code": {"type": "string", "description": "Python code to execute"}},
                "required": ["code"],
            },
        ),
        lambda args: macro_runner.run(args.get("code", "")),
    )

    context_builder = ContextBuilder(exporter, listener, config)
    manager = ConversationManager(config, context_builder, registry)

    window = MainWindow(manager)
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Run the full test suite one final time**

```bash
pytest tests/unit/ -v
```

Expected: all tests PASS.

- [ ] **Step 3: Commit**

```bash
git add cadtool_freecad/app/main.py
git commit -m "feat: application entry point — wire all components, FreeCAD startup check"
```

---

### Task 23: Smoke test the full app

- [ ] **Step 1: Create a minimal config file**

```bash
mkdir -p ~/.cadtool
cat > ~/.cadtool/config.toml << 'EOF'
[provider]
name = "claude"
api_key = "YOUR_ANTHROPIC_API_KEY"
model = "claude-haiku-4-5-20251001"
EOF
```

Replace `YOUR_ANTHROPIC_API_KEY` with a real key, or use `name = "ollama"` with a local Ollama instance.

- [ ] **Step 2: Launch the app**

```bash
cadtool
```

Expected outcomes to verify manually:
- App window opens with a dark sidebar on the right
- The FreeCAD viewport placeholder (dark background) or actual FreeCAD viewport is visible
- `AI Assistant` dock panel is visible on the right
- Typing a message in the input box and pressing Enter sends it; a streaming response appears
- Pressing `Ctrl+K` opens the command palette overlay centered on screen
- Pressing `Esc` in the command palette closes it
- Without FreeCAD installed: a dialog box appears with installation instructions

- [ ] **Step 3: Add .gitignore**

```bash
cat > .gitignore << 'EOF'
__pycache__/
*.pyc
*.egg-info/
dist/
build/
.venv/
.superpowers/
*.cadtool-history.json
EOF
git add .gitignore
git commit -m "chore: add .gitignore"
```

---

## Self-Review

### Spec coverage check

| Spec requirement | Covered by task |
|---|---|
| Standalone Python app (not FreeCAD addon) | Task 1, 22 |
| PySide6 UI framework | Task 1, 18–21 |
| FreeCAD imported as library | Task 6, 22 |
| Docked chat panel | Task 19, 21 |
| Command palette (Ctrl+K) | Task 20, 21 |
| Pluggable provider interface | Task 9 |
| Claude provider | Task 10 |
| OpenAI provider | Task 11 |
| Ollama provider | Task 12 |
| Config from `~/.cadtool/config.toml` | Task 2 |
| ConversationManager orchestration | Task 17 |
| ContextBuilder with snapshot | Task 16 |
| SnapshotExporter → JSON | Task 7 |
| EventListener → stale marking | Task 8 |
| DocumentBridge | Task 6 |
| ToolRegistry | Task 13 |
| Base tools (get_objects, get_props, undo, redo) | Task 14 |
| MacroRunner with rollback | Task 15 |
| FreeCAD startup error dialog | Task 22 |
| Snapshot truncation | Task 7 (to_json max_chars) |
| JSON history persistence | Task 4 |

All spec requirements are covered.
