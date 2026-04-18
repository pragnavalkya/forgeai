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
