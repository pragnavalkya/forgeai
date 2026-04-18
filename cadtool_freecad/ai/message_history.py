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
