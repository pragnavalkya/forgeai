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
