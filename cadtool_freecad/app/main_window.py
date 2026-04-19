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
