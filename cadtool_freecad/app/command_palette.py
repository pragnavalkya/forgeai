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
