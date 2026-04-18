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
