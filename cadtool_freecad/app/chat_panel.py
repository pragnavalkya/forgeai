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
