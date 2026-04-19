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
